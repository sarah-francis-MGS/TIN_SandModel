#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Create TIN Surfaces
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: November 2022
'''
This script creates TIN top and base surfaces for quaternary units. Base surface
TINs are created by combining mask edge points, vertices from cross section
strat lines, strat line/lixpy intersections, control points, and bedrock points. 
Top surface TINs are created by using the base of all overlying units.
'''

# %% Import modules and define functions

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

# Define function to check for geometry type

def correctGeometry(file, geometry1, geometry2):
    desc = arcpy.Describe(file)
    if not desc.shapeType == geometry1:
        if not desc.shapeType == geometry2:
            printerror("Error: {0} does not have {1} geometry.".format(os.path.basename(file), geometry1))
    #else: printit("{0} has {1} geometry.".format(os.path.basename(file), geometry))

# %% 2 Set parameters to work in testing and compiled geopocessing tool

if (len(sys.argv) > 1):
    sandmodel_gdb = arcpy.GetParameterAsText(0)
    final_output_folder = arcpy.GetParameterAsText(1) # final TINs folder
    scratch_location = arcpy.GetParameterAsText(2)
    unit_masks_file = arcpy.GetParameterAsText(3)
    #unit_masks_unit_field = arcpy.GetParameterAsText(4)
    surf_tin = arcpy.GetParameterAsText(4)
    bed_tin = arcpy.GetParameterAsText(5)
    surf_thick = int(arcpy.GetParameterAsText(6)) #default thickness for surface units that don't cross a xsln
    delete_temp_files = arcpy.GetParameter(7)
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    sandmodel_gdb = r'D:\TIN_SandModel_Programming\Testing111522\SandModeling_TIN.gdb'
    final_output_folder = r'D:\TIN_SandModel_Programming\Testing111522\final_TINs' # final TINs folder
    scratch_location = r'D:\TIN_SandModel_Programming\Testing111522\scratch'
    unit_masks_file = r'D:\TIN_SandModel_Programming\Testing111522\unit_masks.gdb\smooth_masks_final'
    #unit_masks_unit_field = 'unit'
    surf_tin = r'D:\DakotaSandModel\TINmodel_101122\surface_TIN'
    bed_tin = r'D:\DakotaSandModel\TINmodel_101122\bedrock_TIN'
    surf_thick = 10 #default thickness for surface units that don't cross a xsln
    delete_temp_files = False

    printit("Variables set with hard-coded parameters for testing.")

#%% 3 Set additional parameters and check that they exist
unit_masks_unit_field = "MapUnit"
FieldExists(unit_masks_file, unit_masks_unit_field)

xsln_pts_file_orig = os.path.join(sandmodel_gdb, 'xsln_pts')
xsln_pts_unit_field = 'MapUnit'
xsln_pts_z_field = 'z_feet'
FileExists(xsln_pts_file_orig)
FieldExists(xsln_pts_file_orig, xsln_pts_unit_field)
FieldExists(xsln_pts_file_orig, xsln_pts_z_field)

unitlist_table = os.path.join(sandmodel_gdb, 'unitlist')
FileExists(unitlist_table)
FieldExists(unitlist_table, "MapUnit")

bedrock_pts_file_orig = os.path.join(sandmodel_gdb, 'points_bedrock')
FileExists(bedrock_pts_file_orig)
bedrock_pts_z_field = "z_feet"
FieldExists(bedrock_pts_file_orig, bedrock_pts_z_field)
bedrock_pts_unit_field = 'MapUnit'
FieldExists(bedrock_pts_file_orig, bedrock_pts_unit_field)

mask_edge_bottom_points = os.path.join(sandmodel_gdb, 'points_bottom_mask_edge')
mask_edge_other_points_orig = os.path.join(sandmodel_gdb, 'points_other_mask_edge')
FileExists(mask_edge_bottom_points)
FileExists(mask_edge_other_points_orig)
mask_edge_unit_field = 'MapUnit'
mask_edge_z_field = "z_feet"
FieldExists(mask_edge_bottom_points, mask_edge_unit_field)
FieldExists(mask_edge_other_points_orig, mask_edge_unit_field)
FieldExists(mask_edge_bottom_points, mask_edge_z_field)

stratlines = os.path.join(sandmodel_gdb, 'stratlines_mapview')
stratline_unit_field = 'MapUnit'
FileExists(stratlines)
FieldExists(stratlines, stratline_unit_field)

control_points_top = os.path.join(sandmodel_gdb, "points_control_top")
control_points_unit_field = 'MapUnit'
working_surf_z_field = 'surf_elevation'
FileExists(control_points_top)
FieldExists(control_points_top, control_points_unit_field)
FieldExists(control_points_top, working_surf_z_field)

control_points_base = os.path.join(sandmodel_gdb, "points_control_base")
FileExists(control_points_base)
FieldExists(control_points_base, control_points_unit_field)
FieldExists(control_points_base, working_surf_z_field)

county_boundary_poly = os.path.join(sandmodel_gdb, 'county_boundary')
FileExists(county_boundary_poly)

#surface_topo_raster = os.path.join(sandmodel_gdb, 'topo_grid_surface')
#FileExists(surface_topo_raster)

# %% 4 Set 3d spatial reference based on xsln points file

spatialref = arcpy.Describe(xsln_pts_file_orig).spatialReference
if spatialref.name == "Unknown":
    printerror("!!ERROR!!: {0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(xsln_pts_file_orig)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(xsln_pts_file_orig)))

#%% 5 Create scratch gdb,scratch folder, and TIN points gdb
arcpy.env.overwriteOutput = True
printit("Creating scratch folder for processing.")

scratch_output_folder = os.path.join(scratch_location, "scratch_ws")
arcpy.management.CreateFolder(scratch_location, "scratch_ws")

scratch_output_gdb = os.path.join(scratch_location, 'scratch_ws.gdb')
arcpy.management.CreateFileGDB(scratch_location, 'scratch_ws.gdb')

TIN_points_gdb = os.path.join(scratch_location, 'TIN_points.gdb')
arcpy.management.CreateFileGDB(scratch_location, 'TIN_points.gdb')

#%% 6 Make a copy of unit masks

#masks_clip = os.path.join(scratch_output_gdb, 'masks_clipped')
#arcpy.analysis.Clip(unit_masks_file, county_boundary_poly, masks_clip)

#changing this to just make a copy of the original masks so I 
#don't have to change variables below
masks_clip = os.path.join(scratch_output_gdb, 'masks_copy')
arcpy.conversion.FeatureClassToFeatureClass(unit_masks_file, scratch_output_gdb, 'masks_copy')

#%% 7 Set up unit list

printit("Creating list of units.")
unitlist = []
with arcpy.da.SearchCursor(unitlist_table, ['MapUnit']) as cursor:
    for row in cursor:
        unit = row[0]
        unitlist.append(unit)

printit("Sorted unit list is below.")
printit(unitlist)

#%% 8 Additional unit lists and unitlist QC

#Create list of surface units that do not cross any xsln
printit("Determining if there are any surface units that do not intersect cross sections.")
stratline_unitlist = []
with arcpy.da.SearchCursor(stratlines, [stratline_unit_field]) as cursor:
    for row in cursor:
        unit = row[0]
        if unit not in stratline_unitlist:
            stratline_unitlist.append(unit)

mask_unitlist = []
with arcpy.da.SearchCursor(masks_clip, [unit_masks_unit_field]) as cursor:
    for row in cursor:
        unit = row[0]
        if unit not in mask_unitlist:
            mask_unitlist.append(unit)
orphan_unitlist = []
for unit in mask_unitlist:
    if unit not in stratline_unitlist:
        orphan_unitlist.append(unit)

if len(orphan_unitlist) > 0:
    printit("Unit(s) {0} do not intersect any cross sections. They will be assigned a default thickness of {1} m.".format(orphan_unitlist, surf_thick))
else:
    printit("All surface units intersect cross sections.")

#check that units in masks and unit list match
printit("Checking that unit list and unit masks have the same units.")
skip_unitlist = []
for unit in unitlist:
    if unit not in mask_unitlist:
        #create  list of units to skip if they don't have a mask.
        skip_unitlist.append(unit)
        printwarning("!!WARNING!!: unit {0} is unit list table but not in the mask file. No surfaces will be created for this unit.".format(unit))
for unit in mask_unitlist:
    if unit not in unitlist:
        printwarning("!!WARNING!!: unit {0} is in mask file but not in the unit list table. No surfaces will be created for this unit.".format(unit))

#remove units from unitlist if there are any to skip
for unit in skip_unitlist:
    if unit in unitlist:
        unitlist.remove(unit)
        printit("Removed {0} from unitlist.".format(unit))
     
#%% 9 Convert xsln points and mask bottom and bedrock points and surface points to 3D 
#so TIN creation can read z geometry instead of specifying an attribute field
#don't convert mask other points yet, those get converted when working surface is made
printit("Converting xsln points, mask bottom edge points, surficial stratline points, and bedrock points to 3D.")
xsln_pts_file = os.path.join(scratch_output_gdb, 'xsln_pts_3d')
arcpy.ddd.FeatureTo3DByAttribute(xsln_pts_file_orig, xsln_pts_file, xsln_pts_z_field)

bedrock_pts_file = os.path.join(scratch_output_gdb, 'bedrock_pts_3d')
arcpy.ddd.FeatureTo3DByAttribute(bedrock_pts_file_orig, bedrock_pts_file, bedrock_pts_z_field)

mask_bottom_pts_3d = os.path.join(scratch_output_gdb, 'mask_bottom_pts_3d')
arcpy.ddd.FeatureTo3DByAttribute(mask_edge_bottom_points, mask_bottom_pts_3d, mask_edge_z_field)

#create copy of mask_edge_other_points so tool can be easily re-run
mask_edge_other_points = os.path.join(scratch_output_gdb, 'points_other_mask_edge_temp')
arcpy.conversion.FeatureClassToFeatureClass(mask_edge_other_points_orig, scratch_output_gdb, 'points_other_mask_edge_temp')

#%% 10 Set xsln points to equal bedrock if they're below

printit("Calculating bedrock values for xsln pts.")
#bedtopo_field = 'bedtopo_value_{0}'.format(datetime.datetime.now().strftime("%f"))
bedtopo_field = 'Z'
#arcpy.sa.ExtractMultiValuesToPoints(xsln_pts_file, [[bedtopo_raster, bedtopo_field]])
arcpy.sa.AddSurfaceInformation(xsln_pts_file, bed_tin, "Z")

printit("Setting points below bedrock to equal bedrock elevation.")
i = 0
with arcpy.da.UpdateCursor(xsln_pts_file, ['SHAPE@Z', bedtopo_field]) as cursor:
    for row in cursor:
        z = row[0]
        bedtopo_value = row[1]
        if z == None:
            continue
        if bedtopo_value == None:
            continue
        if z < bedtopo_value - 0.5:
            i += 1
            new_z = bedtopo_value
            row[0] = new_z
            cursor.updateRow(row)
            #cursor.deleteRow()

printit("Updated z values for {0} points.".format(i))

#%% 11 Create unit TINs for surface units that do not cross any xsln ('orphan units')

working_surf = surf_tin
arcpy.env.overwriteOutput = True

for unit in orphan_unitlist:
    printit("Working on surfaces for units that don't cross any xslns")
    # Create feature layer of current unit mask
    printit("Creating feature layer of mask for unit {0}.".format(unit))
    mask_where_clause = "{0}='{1}'".format(unit_masks_unit_field, unit)
    unit_mask = unit + "_mask"
    arcpy.management.MakeFeatureLayer(masks_clip, unit_mask, mask_where_clause)
    
    # Copy working_surf TIN and name it "unit_top"
    printit("Creating top TIN for unit {0}. Time is {1}.".format(unit, datetime.datetime.now()))
    unit_top = os.path.join(scratch_output_folder, unit + "_top")
    arcpy.ddd.CopyTin(working_surf, unit_top)
    # Edit unit_top TIN and clip it to unit mask
    printit("Clipping top TIN to unit mask.")
    arcpy.ddd.EditTin(unit_top, [[unit_mask, "<None>", "<None>", "Hard_Clip", False]])
    
    # Create feature layer of current mask other points
    #printit("Creating feature layer of mask edge other points for unit {0}".format(unit))
    mask_other_pts = unit + 'mask_other_points'
    point_where_clause = "{0}='{1}'".format(mask_edge_unit_field, unit)
    arcpy.management.MakeFeatureLayer(mask_edge_other_points, mask_other_pts, point_where_clause)
    
    # Convert unit mask other points to 3D using working surface TIN
    arcpy.ddd.AddSurfaceInformation(mask_other_pts, working_surf, 'Z')
    mask_other_points_3d = os.path.join(scratch_output_gdb, unit + "_mask_other_points_3d")
    arcpy.ddd.FeatureTo3DByAttribute(mask_other_pts, mask_other_points_3d, 'Z')
    
    # Buffer unit mask with negative value to create area inside of unit mask
    mask_inside_buffer = os.path.join(scratch_output_gdb, unit + "_mask_inside_buff")
    arcpy.analysis.Buffer(unit_mask, mask_inside_buffer, -5)
    # Copy unit top TIN and edit (clip it) to the inside unit mask area
    clip_unit_top = os.path.join(scratch_output_gdb, unit + "_base_temp")
    arcpy.ddd.CopyTin(unit_top, clip_unit_top)
    arcpy.ddd.EditTin(clip_unit_top, [[mask_inside_buffer, "<None>", "<None>", "Hard_Clip", False]] )
    
    # Get TIN nodes from clipped unit top TIN
    printit("Getting TIN nodes from unit top surface.")
    temp_base_points = os.path.join(scratch_output_gdb, unit + "_temp_base_points")
    arcpy.ddd.TinNode(clip_unit_top, temp_base_points)
    
    # Subtract 10 from z values. These are the base points for the unit
    printit("Subtracting default surface thickness {0} from z values to make base surface.".format(surf_thick))
    i = 0
    with arcpy.da.UpdateCursor(temp_base_points, ['SHAPE@Z']) as cursor:
        for point in cursor:
            i += 1
            z = point[0]
            new_z = z - surf_thick
            point[0] = new_z
            cursor.updateRow(point)
    printit("Updated z values for {0} points.".format(i))  

    # Merge unit points (mask_pts other and unit base points). Call it "unit_pts"
    #printit("Merging together unit points.")
    unit_points_all = os.path.join(TIN_points_gdb, unit + "_points_all")
    arcpy.management.Merge([temp_base_points, mask_other_points_3d], unit_points_all)
    
    # Create new TIN from merged unit points. Name it unit_base.
    # unit_base_temp because it will get corrected to bedrock after this loop
    printit("Creating new TIN from unit points. This is the unit base for {0}.".format(unit))
    unit_base = os.path.join(scratch_output_folder, unit + "_base")
    arcpy.ddd.CreateTin(unit_base, spatialref, unit_points_all)
    # Edit unit_base TIN to clip it to the unit mask
    arcpy.ddd.EditTin(unit_base, [[unit_mask, "<None>", "<None>", "Hard_Clip", False]])
    
    # copy working_surf and name it "unit_working_surf_temp"
    printit("Creating new working surface. Copying TIN.")
    unit_surf_temp = os.path.join(scratch_output_folder, unit + "_surf")
    arcpy.ddd.CopyTin(working_surf, unit_surf_temp)
    # Edit unit_working_surf_temp to erase out the areas inside the unit mask
    arcpy.ddd.EditTin(unit_surf_temp, [[unit_mask, "<None>", "<None>", "Hard_Erase", False]])
    # Convert unit_working_surf_temp to points
    printit("Converting TIN nodes to points.")
    unit_surf_temp_points = os.path.join(scratch_output_gdb, unit + "_surf_temp_points")
    arcpy.ddd.TinNode(unit_surf_temp, unit_surf_temp_points)
    
    # Merge unit_working_surf_temp_pts with unit_pts. Call it unit_working_surf_pts
    #append instead of merge?
    printit("Merging points to use to create new working surface.")
    unit_surf_points = os.path.join(scratch_output_gdb, unit + "_surf_points")
    arcpy.management.Merge([unit_surf_temp_points, unit_points_all], unit_surf_points)
    
    # Create TIN with unit_working_surf_pts. Call it unit_working_surf.
    printit("Creating new working surface.")
    unit_working_surf = os.path.join(scratch_output_folder, unit + "_surf")
    arcpy.ddd.CreateTin(unit_working_surf, spatialref, unit_surf_points)
    
    # Set new working surface
    working_surf = unit_working_surf

#%% 12 Remove "orphan units" from unitlist

if len(orphan_unitlist) > 0:    
    printit("Removing orphan surface units from unit list.")

for unit in orphan_unitlist:
    if unit in unitlist:
        unitlist.remove(unit)
  
#%% 13 Create unit TINs
arcpy.env.overwriteOutput = True
i = 0

for unit in unitlist:
    i+=1

    # Create feature layer of current unit mask
    printit("Working on unit {0}, number {1} out of {2} units. Time is {3}.".format(unit, i, len(unitlist), datetime.datetime.now().strftime("%X")))
    mask_where_clause = "{0}='{1}'".format(unit_masks_unit_field, unit)
    unit_mask = unit + "_mask"
    arcpy.management.MakeFeatureLayer(masks_clip, unit_mask, mask_where_clause)
    
    # Copy working_surf TIN and name it "unit_top"
    printit("Creating top TIN for unit {0}".format(unit))
    unit_top = os.path.join(scratch_output_folder, unit + "_top")
    arcpy.ddd.CopyTin(working_surf, unit_top)
    # Edit unit_top TIN and clip it to unit mask
    arcpy.ddd.EditTin(unit_top, [[unit_mask, "<None>", "<None>", "Hard_Clip", False]])
    
    #Create feature layer of unit control points top
    control_point_where_clause = "{0}='{1}'".format(control_points_unit_field, unit)
    control_pts_top = unit + '_control_points_top'
    arcpy.management.MakeFeatureLayer(control_points_top, control_pts_top, control_point_where_clause)
    
    # Add working surface TIN value to control points
    arcpy.ddd.AddSurfaceInformation(control_pts_top, working_surf, 'Z')
    arcpy.management.CalculateField(control_pts_top, working_surf_z_field, "!{0}!".format('Z'))
    #Add unit top TIN value to control points for the unit
    arcpy.sa.AddSurfaceInformation(control_pts_top, unit_top, "Z")
    #Use update cursor to set z values equal to working surface if they're not equal
    i_surf = 0
    i_delete = 0
    with arcpy.da.UpdateCursor(control_pts_top, ['Z', working_surf_z_field]) as cursor:
        for point in cursor:
            z_unit_top = point[0]
            z_working_surface = point[1]
            if z_working_surface == None:
                i_delete += 1
                cursor.deleteRow()
                continue
            if z_unit_top == None:
                i_delete += 1
                cursor.deleteRow()
                continue
            #if the unit top is greater than working surface + 1
            if z_unit_top > z_working_surface + 1:
                i_surf +=1
                #make the new unit top value equal to working surface
                new_z_unit_top = z_working_surface
                point[0] = new_z_unit_top
                cursor.updateRow(point)
            #if the unit top is less than working surface - 1
            elif z_unit_top < z_working_surface - 1:
                i_surf +=1
                #make the new unit top value equal to working surface
                new_z_unit_top = z_working_surface
                point[0] = new_z_unit_top
                cursor.updateRow(point)
            #delete control points where no correction is needed (TIN is already approximately equal to working surface)
            else:
                i_delete += 1
                cursor.deleteRow()
    printit("Kept {0} control points to ensure top TIN matches working surface. Deleted {1} points where no correction was needed.".format(i_surf, i_delete))

    #convert control points to 3d using "Z" field
    control_pts_top_3d = os.path.join(scratch_output_gdb, unit + "_control_pts_top_3d")
    arcpy.ddd.FeatureTo3DByAttribute(control_pts_top, control_pts_top_3d, 'Z')

    #Edit TIN to add control points to unit top TIN
    if i_surf > 0:
        printit("Adding new control points to unit top TIN.")
        arcpy.ddd.EditTin(unit_top, [control_pts_top_3d, 'Shape', "<None>", 'Mass_Points', True])

    # Edit unit_top TIN and clip it to unit mask
    arcpy.ddd.EditTin(unit_top, [[unit_mask, "<None>", "<None>", "Hard_Clip", False]])

    # Create feature layer of current unit xsln/lixpy (xyz) points
    point_where_clause = "{0}='{1}'".format(xsln_pts_unit_field, unit)
    unit_points = unit + '_pts'
    arcpy.management.MakeFeatureLayer(xsln_pts_file, unit_points, point_where_clause)
    
    # Create feature layer of current bedrock unit points
    point_where_clause = "{0}='{1}'".format(bedrock_pts_unit_field, unit)
    bedrock_unit_points = unit + 'bedrock_pts'
    arcpy.management.MakeFeatureLayer(bedrock_pts_file, bedrock_unit_points, point_where_clause)
    
    # Create feature layer of current mask bottom points
    point_where_clause = "{0}='{1}'".format(mask_edge_unit_field, unit)
    mask_bottom_pts = unit + 'mask_bottom_points'
    arcpy.management.MakeFeatureLayer(mask_bottom_pts_3d, mask_bottom_pts, point_where_clause)
    
    # Create feature layer of current mask other points
    mask_other_pts = unit + 'mask_other_points'
    arcpy.management.MakeFeatureLayer(mask_edge_other_points, mask_other_pts, point_where_clause)
    
    # Convert unit mask other points to 3D using working surface TIN
    arcpy.ddd.AddSurfaceInformation(mask_other_pts, working_surf, 'Z')
    mask_other_points_3d = os.path.join(scratch_output_gdb, unit + "_mask_other_points_3d")
    arcpy.ddd.FeatureTo3DByAttribute(mask_other_pts, mask_other_points_3d, 'Z')
    
    # Merge unit points (mask_pts other and bottom, xsln pts, control pts, bedrock points)
    unit_points_all = os.path.join(TIN_points_gdb, unit + "_points_all")
    #arcpy.management.Merge([mask_other_points_3d, mask_bottom_pts, unit_points, bedrock_unit_points, surf_strat_pts], unit_points_all)
    arcpy.management.Merge([mask_other_points_3d, mask_bottom_pts, unit_points, bedrock_unit_points], unit_points_all)
    
    #add surface topo z information to attribute and determine if any points are above it. Set them to equal surface if they're above.
    printit("Correcting for surface topography.")
    i_surf = 0
    arcpy.sa.AddSurfaceInformation(unit_points_all, surf_tin, "Z")
    with arcpy.da.UpdateCursor(unit_points_all, ['SHAPE@Z', 'Z']) as cursor:
        for point in cursor:
            z_geom = point[0]
            surf_geom = point[1]
            if surf_geom == None:
                continue
            if z_geom == None:
                continue
            if z_geom > surf_geom:
                i_surf += 1
                point[0] = surf_geom
                cursor.updateRow(point)
    printit("Corrected z geometry for {0} points.".format(i_surf))

    # Create new TIN from merged unit points. Name it unit_base.
    printit("Creating base TIN")
    unit_base = os.path.join(scratch_output_folder, unit + "_base")
    arcpy.ddd.CreateTin(unit_base, spatialref, unit_points_all)
    
    #create feature layer of current unit control points base
    control_point_where_clause = "{0}='{1}'".format(control_points_unit_field, unit)
    control_pts_base = unit + '_control_points_base'
    arcpy.management.MakeFeatureLayer(control_points_base, control_pts_base, control_point_where_clause)
    
    printit("Correcting for working surface elevation.")
    # Add working surface TIN value to control points
    arcpy.ddd.AddSurfaceInformation(control_pts_base, working_surf, 'Z')
    arcpy.management.CalculateField(control_pts_base, working_surf_z_field, "!{0}!".format('Z'))
    #Add unit base TIN value to control points for the unit
    arcpy.sa.AddSurfaceInformation(control_pts_base, unit_base, "Z")
    #Use update cursor to set z values less than working surface if they're above
    i_surf = 0
    i_delete = 0
    with arcpy.da.UpdateCursor(control_pts_base, ['Z', working_surf_z_field]) as cursor:
        for point in cursor:
            z_unit_base = point[0]
            z_working_surface = point[1]

            if z_working_surface == None:
                i_delete += 1
                cursor.deleteRow()
                continue
            if z_unit_base == None:
                i_delete += 1
                cursor.deleteRow()
                continue
            #if the unit base is greater than working surface
            if z_unit_base > z_working_surface:
                i_surf +=1
                #make the new unit base value equal to land surface minus 3
                new_z_unit_base = z_working_surface - 3
                point[0] = new_z_unit_base
                cursor.updateRow(point)
            #delete surface points where no correction is needed (TIN is already below land surface)
            elif z_unit_base <= z_working_surface:
                i_delete += 1
                cursor.deleteRow()
    printit("Kept {0} control points to ensure TIN is below overlying units. Deleted {1} points where no correction was needed.".format(i_surf, i_delete))
    
    #convert control points to 3d using "Z" field
    control_pts_base_3d = os.path.join(scratch_output_gdb, unit + "_control_pts_base_3d")
    arcpy.ddd.FeatureTo3DByAttribute(control_pts_base, control_pts_base_3d, 'Z')
      
    #Edit TIN to add control points to unit base TIN
    if i_surf > 0:
        printit("Adding new control points to unit base TIN.")
        arcpy.ddd.EditTin(unit_base, [control_pts_base_3d, 'Shape', "<None>", 'Mass_Points', True])
    
    # Edit unit_base TIN to clip it to the unit mask
    arcpy.ddd.EditTin(unit_base, [[unit_mask, "<None>", "<None>", "Hard_Clip", False]])

    #append control points to merged unit points all
    arcpy.management.Append(control_pts_base_3d, unit_points_all, "NO_TEST")
    
    # copy working_surf and name it "unit_working_surf_temp"
    printit("Creating new working surface.")
    unit_surf_temp = os.path.join(scratch_output_folder, unit + "_surf")
    arcpy.ddd.CopyTin(working_surf, unit_surf_temp)
    # Edit unit_working_surf_temp to erase out the areas inside the unit mask
    arcpy.ddd.EditTin(unit_surf_temp, [[unit_mask, "<None>", "<None>", "Hard_Erase", False]])
    # Convert unit_working_surf_temp to points
    unit_surf_temp_points = os.path.join(scratch_output_gdb, unit + "_surf_temp_points")
    arcpy.ddd.TinNode(unit_surf_temp, unit_surf_temp_points)
    
    # Merge unit_working_surf_temp_pts with unit_pts 
    unit_surf_points = os.path.join(scratch_output_gdb, unit + "_surf_points")
    arcpy.management.Merge([unit_surf_temp_points, unit_points_all], unit_surf_points)
    
    # Create TIN with unit_surf_pts
    unit_working_surf = os.path.join(scratch_output_folder, unit + "_surf")
    arcpy.ddd.CreateTin(unit_working_surf, spatialref, unit_surf_points)
    
    # Set new working surface
    working_surf = unit_working_surf

#%% 14 Decimate TIN nodes to save on data storage
printit("Decimating TIN nodes to reduce data storage.")

arcpy.env.workspace = scratch_output_folder
#list base TINs
base_tin_list = arcpy.ListFiles("*base")
for tin in base_tin_list:
    printit("Working on {0}".format(tin))
    #decimate TIN nodes
    out_tin = os.path.join(final_output_folder, tin)
    try: arcpy.ddd.DecimateTinNodes(tin, out_tin, 'Z_TOLERANCE', '', 1) 
    except:
        printit("Unable to decimate nodes for {0}. Copying full resolution TIN to output folder.".format(tin))
        arcpy.ddd.CopyTin(tin, out_tin)

arcpy.env.workspace = scratch_output_folder
top_tin_list = arcpy.ListFiles("*top")
for tin in top_tin_list:
    printit("Working on {0}".format(tin))
    #decimate TIN nodes
    out_tin = os.path.join(final_output_folder, tin)
    try: arcpy.ddd.DecimateTinNodes(tin, out_tin, 'Z_TOLERANCE', '', 1) 
    except:
        printit("Unable to decimate nodes for {0}. Copying full resolution TIN to output folder.".format(tin))
        arcpy.ddd.CopyTin(tin, out_tin)

#%% 15 Delete temporary workspaces

if delete_temp_files == True:
    try: arcpy.management.Delete(scratch_output_folder)
    except: printit("Unable to delete scratch folder {0}".format(scratch_output_folder))
    try: arcpy.management.Delete(scratch_output_gdb)
    except: printit("Unable to delete scratch gdb {0}".format(scratch_output_gdb))
    try: arcpy.management.Delete(TIN_points_gdb)
    except: printit("Unable to delete TIN points gdb {0}".format(TIN_points_gdb))

# %% 16 Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))