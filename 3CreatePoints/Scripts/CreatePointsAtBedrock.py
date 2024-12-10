#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Create Points at Bedrock
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: November 2022
'''
This script creates control points on the bedrock TIN surface to ensure that
base units reach the bedrock surface, preventing gaps from forming in the sand 
model output. It creates a point in each bedrock raster cell and assigns 
elevation based on TIN elevation at each point. It then uses the unit masks 
and unit list text file to assign each point to the unit that is lowest in
stratigraphic order at that location. Output is a single point file with 
elevation (z_feet) and unit attributes.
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
        printerror("!!ERROR!!: {0} does not exist.".format(os.path.basename(file)))
    #else: printit("{0} found.".format(os.path.basename(file)))
    
def FieldExists(dataset, field_name):
    if field_name in [field.name for field in arcpy.ListFields(dataset)]:
        return True
    else:
        printerror("!!ERROR!!: {0} field does not exist in {1}."
                .format(field_name, os.path.basename(dataset)))

# %% Set parameters to work in testing and compiled geopocessing tool

if (len(sys.argv) > 1):
    sandmodel_gdb = arcpy.GetParameterAsText(0)
    scratch_location = arcpy.GetParameterAsText(1)
    bed_tin = arcpy.GetParameterAsText(2)
    unit_masks = arcpy.GetParameterAsText(3)
    #unit_field = arcpy.GetParameterAsText(4)
    delete_temp_files = arcpy.GetParameter(4)
    
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    sandmodel_gdb = r'D:\TIN_SandModel_Programming\bedrock_pts\SandModeling_TIN.gdb'
    scratch_location = r'D:\TIN_SandModel_Programming\bedrock_pts\scratch'
    bed_tin = r'D:\DakotaSandModel\TINmodel_101122\bedrock_TIN' #bedrock TIN
    unit_masks = r'D:\DakotaSandModel\TINmodel_101122\unit_masks.gdb\smooth_masks_final'
    #unit_field = 'unit'
    delete_temp_files = False
    
    printit("Variables set with hard-coded parameters for testing.")

#%% Create output locations and additional parameters

arcpy.management.CreateFileGDB(scratch_location, "scratch_bp.gdb")
temp_location = os.path.join(scratch_location, "scratch_bp.gdb")

output_fc = os.path.join(sandmodel_gdb, "points_bedrock")
bedtopo = os.path.join(sandmodel_gdb, "topo_grid_bedrock")
unitlist_table = os.path.join(sandmodel_gdb, 'unitlist')
county_boundary = os.path.join(sandmodel_gdb, 'county_boundary')

FileExists(county_boundary)
FileExists(bedtopo)
FileExists(unitlist_table)
unit_field = "MapUnit"
FieldExists(unitlist_table, unit_field)
FieldExists(unit_masks, unit_field)

#%% Set spatial reference based on unit masks

spatialref = arcpy.Describe(unit_masks).spatialReference
if spatialref.name == "Unknown":
    printerror("!!ERROR!!: {0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(unit_masks)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(unit_masks)))

#%% make list of x and y values based on county boundary extent and point spacing

printit("Getting x and y extent from county boundary file.")
#add or subtract point_spacing to make sure it goes to the edge
point_spacing = 30
desc = arcpy.Describe(county_boundary)
xmin = int(desc.extent.XMin) - point_spacing
xmax = int(desc.extent.XMax) + point_spacing
ymin = int(desc.extent.YMin) - point_spacing
ymax = int(desc.extent.YMax) + point_spacing

#make empty lists for x and y values
x_values = []
y_values = []

#populate lists
for x in range(xmin, xmax, point_spacing):
    x_values.append(x)

for y in range(ymin, ymax, point_spacing):
    y_values.append(y)

#%% Create coordinate point list

pointlist = []
for x in x_values:
    for y in y_values:
        point = arcpy.Point(x,y)
        pointlist.append(point)
        
#%% Create geometry in temp point file
arcpy.env.overwriteOutput = True
printit("Creating points in temp point file.")

bedrock_pts_temp = os.path.join(temp_location, "raster_pts_temp")
arcpy.management.CreateFeatureclass(temp_location, "raster_pts_temp", 'POINT', '', '', '', spatialref)

#%%
pt_count = 0

with arcpy.da.InsertCursor(bedrock_pts_temp, ['SHAPE@']) as cursor:
    for point in pointlist:
        pt_count +=1
        if pt_count % 100000 == 0:
            printit("Working on point {0} out of {1}".format(pt_count, len(pointlist)))
        cursor.insertRow([point])

#%% Raster to point to create a point inside of every raster cell
#this creates a point inside of every raster cell, but actualy surface
#elevation information actually comes from the TIN
'''
arcpy.env.overwriteOutput = True
printit("Creating a point inside every raster cell.")
bedrock_pts_temp = os.path.join(temp_location, "raster_pts_temp")
arcpy.conversion.RasterToPoint(bedtopo, bedrock_pts_temp)
'''
#%% Tin Node tool to make points out of every node in bedrock TIN
#the points aren't dense enough in some areas to actually follow bedrock surface
#in places with not dense points and mask edge goes to working surface, a gap is created

#bedrock_pts_temp = os.path.join(temp_location, "raster_pts_temp")
#arcpy.ddd.TinNode(bed_tin, bedrock_pts_temp, 'z_feet')

#%% Create unit field

printit("Adding unit field to points.")
arcpy.management.AddField(bedrock_pts_temp, unit_field, "TEXT", '', '', 12)
printit("Adding z_feet field to points and calculating to equal bedrock TIN.")
arcpy.management.AddField(bedrock_pts_temp, 'z_feet', 'DOUBLE')
#CALCULATES Z FEET FIELD BASED ON TIN, NOT RASTER
arcpy.ddd.AddSurfaceInformation(bedrock_pts_temp, bed_tin, 'Z')
arcpy.management.CalculateField(bedrock_pts_temp, 'z_feet', "!{0}!".format('Z'))

#%% Create unit list variable based on reversed order of units 
printit("Creating list of units from bottom to top.")
unitlist = []
with arcpy.da.SearchCursor(unitlist_table, [unit_field]) as cursor:
    for row in cursor:
        unit = row [0]
        unitlist.append(unit)
        
unitlist.reverse()
printit("Unitlist in reverse order is {0}.".format(unitlist))

#%% Check that unit list and masks file match
printit("Checking that unit list and unit masks have the same units.")

mask_unitlist = []
with arcpy.da.SearchCursor(unit_masks, [unit_field]) as cursor:
    for row in cursor:
        unit = row [0]
        if unit not in mask_unitlist:
            mask_unitlist.append(unit)

for unit in unitlist:
    if unit not in mask_unitlist:
        printwarning("!!WARNING!!: unit {0} is unit list table but not in the mask file. No points will be assigned to this unit.".format(unit))
        
for unit in mask_unitlist:
    if unit not in unitlist:
        printwarning("!!WARNING!!: unit {0} is in mask file but not in the unit list table. No points will be assigned to this unit.".format(unit))
        
#%% Create feature layer of bedrock points
pts_lyr = "pts_lyr"
arcpy.management.MakeFeatureLayer(bedrock_pts_temp, pts_lyr)

#%% Loop through unit list and assign units to points
arcpy.env.overwriteOutput = True

printit("Assigning units to bedrock points.")
for unit in unitlist:
    printit("Working on {0}.".format(unit))
    where_clause = "{0}='{1}'".format(unit_field, unit)
    #select unit mask polygons that have current unit in the unit field
    mask_lyr = "mask_lyr" + unit
    arcpy.management.MakeFeatureLayer(unit_masks, mask_lyr, where_clause)
    
    #select bedrock points that are within temp mask file
    arcpy.management.SelectLayerByLocation(pts_lyr, 'WITHIN', mask_lyr)
    temp_bedrock_pts_path = os.path.join(temp_location, unit + "_pts")
    
    #copy selected bedrock points to new file with unit name in the output
    arcpy.management.CopyFeatures(pts_lyr, temp_bedrock_pts_path)
    
    #delete selected points from bedrock points layer
    arcpy.management.DeleteFeatures(pts_lyr)
    #populate unit field in output

    arcpy.management.CalculateField(temp_bedrock_pts_path, unit_field, "'{0}'".format(unit))
    #delete temporary mask layer
    arcpy.management.Delete(mask_lyr)
    
arcpy.management.Delete(pts_lyr)

#%% Merge all bedrock points files together
arcpy.env.overwriteOutput = True
#list all files
printit("Listing all point files in temporary storage.")
arcpy.env.workspace = temp_location
temp_pt_filenames = arcpy.ListFeatureClasses("*_pts")
temp_pt_files = []
for fc in temp_pt_filenames:
    path = os.path.join(temp_location, fc)
    temp_pt_files.append(fc)

#merge them together
printit("Merging temporary point files into a single file.")
arcpy.management.Merge(temp_pt_files, output_fc)

#%% Delete temporary files
if delete_temp_files == True:
    printit("Deleting temporary files.")
    try:
        arcpy.management.Delete(temp_location)
    except:
        printit("Unable to delete scratch gdb {0}.".format(temp_location))
    
# %% Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))
