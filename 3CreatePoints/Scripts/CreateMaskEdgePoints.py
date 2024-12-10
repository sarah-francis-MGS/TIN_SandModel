#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Create Mask Edge Points
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: November 2022
'''
This script creates points along the edge of unit masks. This ensures that units
pinch out against overlying units, or reach the bedrock surface if the unit is
at the base. The script converts mask polygons to lines, and then splits them
into 2 categories: mask edges that are at the base of the stratigraphy, and
mask edges that are not at the base of the stratigraphy. It uses the unit list
to determine unit order. Once the lines are split into 2 files, it creates
points along each line segment at 100m spacing, retaining unit information in 
the output points file. Bedrock elevation is added to the output base unit points
in a "z_feet" attribute. Final output is 2 point feature classes: 
"bottom_mask_points" and "other_mask_points".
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
    #variable = arcpy.GetParameterAsText(0)
    sandmodel_gdb = arcpy.GetParameterAsText(0)
    bed_TIN = arcpy.GetParameterAsText(1)#bedrock TIN
    mask_polys = arcpy.GetParameterAsText(2)
    #unit_field = arcpy.GetParameterAsText(3)
    scratch_location = arcpy.GetParameterAsText(3)
    point_spacing = int(arcpy.GetParameterAsText(4))
    delete_temp_files = arcpy.GetParameter(5)
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    sandmodel_gdb = r'D:\DakotaSandModel\TINmodel_101122\SandModeling_TIN.gdb'
    bed_TIN = r'D:\DakotaSandModel\TINmodel_101122\bedrock_TIN' #bedrock TIN
    mask_polys = r'D:\DakotaSandModel\TINmodel_101122\unit_masks.gdb\smooth_masks_final'
    #unit_field = "unit"
    scratch_location = r'D:\DakotaSandModel\TINmodel_101122\scratch'
    point_spacing = 100
    delete_temp_files = False
    printit("Variables set with hard-coded parameters for testing.")

#%% Set additional parameters

#bedtopo_raster = os.path.join(sandmodel_gdb, 'topo_grid_bedrock')
unitlist_table = os.path.join(sandmodel_gdb, 'unitlist')
output_gdb = sandmodel_gdb

#FileExists(bedtopo_raster)
FileExists(unitlist_table)
unit_field = "MapUnit"
FieldExists(unitlist_table, unit_field)
FieldExists(mask_polys, unit_field)

# %% Set 3d spatial reference based on xsln points file

spatialref = arcpy.Describe(mask_polys).spatialReference
if spatialref.name == "Unknown":
    printerror("!!ERROR!!: {0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(mask_polys)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(mask_polys)))


#%% Create scratch gdb
arcpy.env.overwriteOutput = True
scratch_gdb = os.path.join(scratch_location, 'scratch_mep.gdb')
arcpy.management.CreateFileGDB(scratch_location, 'scratch_mep.gdb')

#%% Set up unit list

printit("Creating list of units.")
unitlist = []
with arcpy.da.SearchCursor(unitlist_table, ['MapUnit']) as cursor:
    for row in cursor:
        unit = row [0]
        unitlist.append(unit)
unitlist.reverse()

#%% Check that unit list and units in unit masks match

printit("Checking that unit list and unit masks have the same units.")

mask_unitlist = []
with arcpy.da.SearchCursor(mask_polys, [unit_field]) as cursor:
    for row in cursor:
        unit = row [0]
        if unit not in mask_unitlist:
            mask_unitlist.append(unit)

for unit in unitlist:
    if unit not in mask_unitlist:
        printwarning("!!WARNING!!: unit {0} is unit list table but not in the mask file. No points will be created for this unit.".format(unit))
        
for unit in mask_unitlist:
    if unit not in unitlist:
        printwarning("!!WARNING!!: unit {0} is in mask file but not in the unit list table. No points will be created for this unit.".format(unit))

#%% Convert unit mask polygons to lines

printit("Converting masks to lines.")
mask_lines = os.path.join(scratch_gdb, "unit_mask_lines")
arcpy.management.FeatureToLine(mask_polys, mask_lines, '', 'ATTRIBUTES')

#%% Split unit mask polys by attribute

printit("Splitting unit masks polygons by unit.")

#create feature dataset for storing split masks
mask_polys_fd = os.path.join(scratch_gdb, 'mask_polys_by_unit')
arcpy.management.CreateFeatureDataset(scratch_gdb, 'mask_polys_by_unit', spatialref)

#create polygon file for each unit mask
for unit in unitlist:
    filename = unit + '_mask_poly'
    printit("Working on {0}".format(filename))
    filepath = os.path.join(mask_polys_fd, filename)
    where_clause = "{0}='{1}'".format(unit_field, unit)
    arcpy.analysis.Select(mask_polys, filepath, where_clause)

#%% Split unit mask lines by attribute

printit("Splitting unit mask lines by unit.")

#create feature dataset for storing split masks
mask_lines_fd = os.path.join(scratch_gdb, 'mask_lines_by_unit')
arcpy.management.CreateFeatureDataset(scratch_gdb, 'mask_lines_by_unit', spatialref)

#create polygon file for each unit mask
for unit in unitlist:
    filename = unit + '_mask_line'
    printit("Working on {0}".format(filename))
    filepath = os.path.join(mask_lines_fd, filename)
    where_clause = "{0}='{1}'".format(unit_field, unit)
    arcpy.analysis.Select(mask_lines, filepath, where_clause)

#%% Create feature dataset for storing bottom unit lines

printit("Creating temporary feature datasets.")
bottom_lines_fd = os.path.join(scratch_gdb, 'bottom_lines_by_unit')
arcpy.management.CreateFeatureDataset(scratch_gdb, 'bottom_lines_by_unit', spatialref)

#%% Create feature dataset for storing unit lines NOT on the bottom

other_lines_fd = os.path.join(scratch_gdb, 'other_lines_by_unit')
arcpy.management.CreateFeatureDataset(scratch_gdb, 'other_lines_by_unit', spatialref)

#%% Copy base unit lines into bottom lines fd

base_unit = unitlist[0]
base_unit_line = os.path.join(mask_lines_fd, base_unit + '_mask_line')
arcpy.conversion.FeatureClassToFeatureClass(base_unit_line, bottom_lines_fd, base_unit + '_mask_line_bot')

#%% Create mask_merge feature class

base_unit_polys = os.path.join(mask_polys_fd, base_unit + '_mask_poly')
arcpy.conversion.FeatureClassToFeatureClass(base_unit_polys, scratch_gdb, 'merge_mask')
merge_mask = os.path.join(scratch_gdb, 'merge_mask')

#%% Delete base unit from unit list to prepare for loop
unitlist.remove(base_unit)

#%% Start loop to create new lines

printit("Creating files with bottom mask lines and other mask lines.")
for unit in unitlist:
    printit("Working on unit {0}".format(unit))
    #find unit lines with all unit mask lines
    unit_line = os.path.join(mask_lines_fd, unit + '_mask_line')
    #clip to merge_mask and save in "other_lines" fd
    unit_line_other = os.path.join(other_lines_fd, unit + '_mask_line_oth')
    arcpy.analysis.Clip(unit_line, merge_mask, unit_line_other)
    #erase lines inside of merge_mask and save in "bottom_lines" fd
    unit_line_bottom = os.path.join(bottom_lines_fd, unit + '_mask_line_bot')
    arcpy.analysis.Erase(unit_line, merge_mask, unit_line_bottom)
    
    #find unit mask polygon and merge it with merge_mask
    unit_poly = os.path.join(mask_polys_fd, unit + '_mask_poly')
    #arcpy.management.Merge([unit_poly, merge_mask], merge_mask)
    arcpy.management.Append(unit_poly, merge_mask, 'NO_TEST')

#%% Merge together all bottom unit lines and dissolve by unit

printit("Merging together files in feature dataset and dissolving by unit.")
arcpy.env.workspace = bottom_lines_fd
bottom_fd_list = arcpy.ListFeatureClasses()
bottom_lines_merge = os.path.join(scratch_gdb, 'bottom_lines_merge')
arcpy.management.Merge(bottom_fd_list, bottom_lines_merge)

bottom_lines_dis = os.path.join(scratch_gdb, 'bottom_lines_dis')
arcpy.management.Dissolve(bottom_lines_merge, bottom_lines_dis, unit_field)

#%% Merge together all other unit lines and dissolve by unit

arcpy.env.workspace = other_lines_fd
other_fd_list = arcpy.ListFeatureClasses()
other_lines_merge = os.path.join(scratch_gdb, 'other_lines_merge')
arcpy.management.Merge(other_fd_list, other_lines_merge)

other_lines_dis = os.path.join(scratch_gdb, 'other_lines_dis')
arcpy.management.Dissolve(other_lines_merge, other_lines_dis, unit_field)

#%% Create points along bottom mask lines and save to output_gdb
printit("Creating points along lines for bottom mask lines.")
bottom_mask_points = os.path.join(output_gdb, "points_bottom_mask_edge")
arcpy.management.GeneratePointsAlongLines(bottom_lines_dis, bottom_mask_points, 'DISTANCE', point_spacing, '', 'END_POINTS')

#%% Create points along other mask lines and save to output_gdb

printit("Creating points along lines for other mask lines.")
other_mask_points = os.path.join(output_gdb, "points_other_mask_edge")
arcpy.management.GeneratePointsAlongLines(other_lines_dis, other_mask_points, 'DISTANCE', point_spacing, '', 'END_POINTS')

#%% Use extract values to points to append bedrock topo value to bottom mask points

printit("Appending bedrock topography value to bottom mask points.")

bedtopo_value_field = "Z"
arcpy.sa.AddSurfaceInformation(bottom_mask_points, bed_TIN, "Z")

#add z value field and calculate to to bedtopo value
arcpy.management.AddField(bottom_mask_points, "z_feet", 'DOUBLE')
arcpy.management.CalculateField(bottom_mask_points, "z_feet", "!{0}!".format(bedtopo_value_field))

#%% Delete scratch gdb

if delete_temp_files == True:
    printit("Deleting temporary scratch gdb.")
    try:
        arcpy.management.Delete(scratch_gdb)
    except:
        printit("Unable to delete scratch geodatabase {0}".format(scratch_gdb))

# %% Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))