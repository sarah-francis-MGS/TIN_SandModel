#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Create Thickness and Depth TINs
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: November 2022
'''
This script creates thickness and depth TIN surfaces from TIN top and base
surfaces.
'''

# %% Import modules

import arcpy
import os
import sys
import datetime

# Record tool start time
toolstart = datetime.datetime.now()

# Define print statement function for testing and compiled geoprocessing tool

def printit(message):
    if (len(sys.argv) > 1):
        arcpy.AddMessage(message)
    else:
        print(message)

def printwarning(message):
    if (len(sys.argv) > 1):
        arcpy.AddWarning(message)
    else:
        print(message)
        
def printerror(message):
    if (len(sys.argv) > 1):
        arcpy.AddError(message)
    else:
        print(message)

# Define file exists function and field exists function

def FileExists(file):
    if not arcpy.Exists(file):
        printerror("Error: {0} does not exist.".format(os.path.basename(file)))
    #else: printit("{0} found.".format(os.path.basename(file)))
    
def FieldExists(dataset, field_name):
    if field_name in [field.name for field in arcpy.ListFields(dataset)]:
        return True
    else:
        printerror("Error: {0} field does not exist in {1}."
                .format(field_name, os.path.basename(dataset)))

# %% Set parameters to work in testing and compiled geopocessing tool

if (len(sys.argv) > 1):
    #variable = arcpy.GetParameterAsText(0)
    surface_tin = arcpy.GetParameterAsText(0)
    tin_folder = arcpy.GetParameterAsText(1) #folder with final TINs 
    unit_masks = arcpy.GetParameterAsText(2)
    #unit_field = arcpy.GetParameterAsText(3)
    county_boundary = arcpy.GetParameterAsText(3)
    main_scratch_folder = arcpy.GetParameterAsText(4)
    delete_temp_files = arcpy.GetParameter(5)
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    surface_tin = r'D:\DakotaSandModel\TINmodel_101122\surface_TIN'
    tin_folder = r'D:\TIN_SandModel_Programming\Testing111522\final_TINs' #folder with TINs
    unit_masks = r'D:\TIN_SandModel_Programming\Testing111522\unit_masks.gdb\smooth_masks_final'
    #unit_field = 'unit'
    county_boundary = r'D:\TIN_SandModel_Programming\Testing111522\SandModeling_TIN.gdb\county_boundary'
    main_scratch_folder = r'D:\TIN_SandModel_Programming\Testing111522\scratch'
    delete_temp_files = False
    printit("Variables set with hard-coded parameters for testing.")

unit_field = "MapUnit"

#%% Set 3d spatial reference based on surface TIN

spatialref = arcpy.Describe(surface_tin).spatialReference
if spatialref.name == "Unknown":
    printerror("!!ERROR!!: {0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(surface_tin)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(surface_tin)))

# %% create scratch gdb and folder
arcpy.env.overwriteOutput = True

arcpy.management.CreateFileGDB(main_scratch_folder, "scratch_td")
scratch_gdb = os.path.join(main_scratch_folder, "scratch_td.gdb")
arcpy.management.CreateFolder(main_scratch_folder, 'scratch_td')
scratch_folder = os.path.join(main_scratch_folder, 'scratch_td')

#%% Clip unit masks file to county boundary
masks_clip = os.path.join(scratch_gdb, 'masks_clip')
arcpy.analysis.Clip(unit_masks, county_boundary, masks_clip)

#%%Make thickness and depth TINs

#make nodes for surface topo
surf_nodes = os.path.join(scratch_gdb, 'surf_nodes')
arcpy.ddd.TinNode(surface_tin, surf_nodes)

#list TIN tops
arcpy.env.workspace = tin_folder
top_list = arcpy.ListFiles("*top")

#%%
for tin_top in top_list:
    unit = tin_top.replace("_top", '')
    #make feature layer of current unit mask with clipped file
    printit("Creating thickness TIN for unit {0}".format(unit))
    where_clause = "{0}='{1}'".format(unit_field, unit)
    unit_mask_clip = unit + '_mask'
    arcpy.management.MakeFeatureLayer(masks_clip, unit_mask_clip, where_clause)
    
    #create top node feature class
    top_nodes = os.path.join(scratch_gdb, tin_top + "_nodes")
    arcpy.ddd.TinNode(tin_top, top_nodes)
    #create base node feature class
    tin_base = tin_top.replace("_top", "_base")
    base_nodes = os.path.join(scratch_gdb, tin_base + "_nodes")
    arcpy.ddd.TinNode(tin_base, base_nodes)
    
    #merge top and base point feature classes
    thick_pts = os.path.join(scratch_gdb, unit + "_thck_pts")
    arcpy.management.Merge([top_nodes, base_nodes], thick_pts)
    #add top_ele and base_ele fields
    arcpy.management.AddFields(thick_pts, [['top_ele', 'FLOAT'], ['base_ele', 'FLOAT']])
    #sample top and base TINs and store values in attributes
    arcpy.ddd.AddSurfaceInformation(thick_pts, tin_top, 'Z')
    arcpy.management.CalculateField(thick_pts, 'top_ele', "!{0}!".format('Z'))
    arcpy.ddd.AddSurfaceInformation(thick_pts, tin_base, 'Z')
    arcpy.management.CalculateField(thick_pts, 'base_ele', "!{0}!".format('Z'))
    
    #update z geometry for points based on top and base elevation fields
    with arcpy.da.UpdateCursor(thick_pts, ['SHAPE@Z', 'top_ele', 'base_ele']) as cursor:
        for point in cursor:
            top_ele = point[1]
            base_ele = point[2]
            if top_ele == None:
                cursor.deleteRow()
                continue
            if base_ele == None:
                cursor.deleteRow()
                continue
            thick = top_ele - base_ele
            point[0] = thick
            cursor.updateRow(point)
    
    #create TIN with thick_pts file and save in scratch folder
    thick_tin_temp = os.path.join(scratch_folder, unit + "_thck_temp")
    arcpy.ddd.CreateTin(thick_tin_temp, spatialref, thick_pts)
    #decimate TIN nodes and save in output folder
    thick_tin = os.path.join(tin_folder, unit + "_thck")
    try: arcpy.ddd.DecimateTinNodes(thick_tin_temp, thick_tin, 'Z_TOLERANCE', '', 1)
    except:
        printit("Unable to decimate TIN nodes. Copying TIN {0} to {1}.".format(thick_tin_temp, tin_folder))
        arcpy.ddd.CopyTIN(thick_tin_temp, thick_tin)
    #edit TIN to clip to unit mask
    arcpy.ddd.EditTin(thick_tin, [[unit_mask_clip, "<None>", "<None>", "Hard_Clip", False]])
    
    printit("Creating depth TIN for unit {0}".format(unit))
    #clip surface nodes to unit mask
    surf_nodes_temp = os.path.join(scratch_gdb, unit + "_surf_nodes")
    arcpy.analysis.Clip(surf_nodes, unit_mask_clip, surf_nodes_temp)
    #merge temp surf nodes with top nodes
    depth_pts = os.path.join(scratch_gdb, unit + "_depth_pts")
    arcpy.management.Merge([top_nodes, surf_nodes_temp], depth_pts)
    #add top_ele and surf_ele fields
    arcpy.management.AddFields(depth_pts, [['top_ele', 'FLOAT'], ['surf_ele', 'FLOAT']])
    #sample top and surface TINs and store values in attributes
    arcpy.ddd.AddSurfaceInformation(depth_pts, surface_tin, 'Z')
    arcpy.management.CalculateField(depth_pts, 'surf_ele', "!{0}!".format('Z'))
    arcpy.ddd.AddSurfaceInformation(depth_pts, tin_top, 'Z')
    arcpy.management.CalculateField(depth_pts, 'top_ele', "!{0}!".format('Z'))
    
    #update z geometry for points based on top and surf elevation fields
    with arcpy.da.UpdateCursor(depth_pts, ['SHAPE@Z', 'top_ele', 'surf_ele']) as cursor:
        for point in cursor:
            top_ele = point[1]
            surf_ele = point[2]
            if top_ele == None:
                cursor.deleteRow()
                continue
            if surf_ele == None:
                cursor.deleteRow()
                continue
            depth = surf_ele - top_ele
            point[0] = depth
            cursor.updateRow(point)
            
    #create TIN with depth_pts file and save in scratch folder
    depth_tin_temp = os.path.join(scratch_folder, unit + "_depth_temp")
    arcpy.ddd.CreateTin(depth_tin_temp, spatialref, depth_pts)
    #decimate TIN nodes and save in output folder
    depth_tin = os.path.join(tin_folder, unit + "_depth")
    try: arcpy.ddd.DecimateTinNodes(depth_tin_temp, depth_tin, 'Z_TOLERANCE', '', 1)
    except:
        printit("Unable to decimate TIN nodes. Copying TIN {0} to {1}".format(depth_tin_temp, tin_folder))
        arcpy.ddd.CopyTin(depth_tin_temp, depth_tin)
    #edit TIN to clip to unit mask
    arcpy.ddd.EditTin(depth_tin, [[unit_mask_clip, "<None>", "<None>", "Hard_Clip", False]])

#%% Delete temp folder and gdb

if delete_temp_files == True:
    
    try: arcpy.management.Delete(scratch_gdb)
    except: printit("Unable to delete gdb {0}".format(scratch_gdb))
    
    try: arcpy.management.Delete(scratch_folder)
    except: printit("Unable to delete folder {0}".format(scratch_folder))

# %% Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))