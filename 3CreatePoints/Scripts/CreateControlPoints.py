#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Create Control Points
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: November 2022
'''
This script creates control points for each unit to ensure that units do not 
float above land surface or overlying units. It creates a point grid using the
point spacing parameter and county boundary, clips the point grid to each unit 
mask to create a network of points inside of every unit mask. Outputs are two 
"points_control" feature classes (top and base) in the sand modeling gdb with 
unit attributes. The file will also contain an empty "surf_elevation" field 
that is used to  store working surface elevation in the "create TIN surfaces" 
script.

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
    unit_masks = arcpy.GetParameterAsText(2)
    #unit_field = arcpy.GetParameterAsText(3)
    point_spacing = int(arcpy.GetParameterAsText(3))
    delete_temp_files = arcpy.GetParameter(4)
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    sandmodel_gdb = r'D:\TIN_SandModel_Programming\ControlPoints_Reprogramming\input.gdb'
    scratch_location = r'D:\TIN_SandModel_Programming\ControlPoints_Reprogramming\scratch'
    unit_masks = r'D:\TIN_SandModel_Programming\ControlPoints_Reprogramming\input.gdb\smooth_masks_final'
    #unit_field = 'unit'
    point_spacing = 1000 #default of 30m
    delete_temp_files = False
    printit("Variables set with hard-coded parameters for testing.")

#%% Create output locations and additional parameters
arcpy.env.overwriteOutput = True

arcpy.management.CreateFileGDB(scratch_location, "scratch_cp.gdb")
temp_location = os.path.join(scratch_location, "scratch_cp.gdb")

output_fc_top = os.path.join(sandmodel_gdb, "points_control_top")
unitlist_table = os.path.join(sandmodel_gdb, 'unitlist')
county_boundary = os.path.join(sandmodel_gdb, 'county_boundary')

FileExists(unitlist_table)
FileExists(county_boundary)

unit_field = "MapUnit"
FieldExists(unitlist_table, unit_field)
FieldExists(unit_masks, unit_field)

#%% Set spatial reference based on unit masks

spatialref = arcpy.Describe(unit_masks).spatialReference
if spatialref.name == "Unknown":
    printerror("!!ERROR!!: {0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(unit_masks)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(unit_masks)))

#%% create empty output file
arcpy.env.overwriteOutput = True

#create empty output file
printit("Creating temporary point file.")
temp_points = os.path.join(temp_location, "temp_points")
arcpy.management.CreateFeatureclass(temp_location, "temp_points", 'POINT', '', '', '', spatialref)
printit("Adding unit field to temp points.")
arcpy.management.AddField(temp_points, "MapUnit", "TEXT", '', '', 12)

#%% make list of x and y values based on county boundary extent and point spacing

printit("Getting x and y extent from county boundary file.")
#add or subtract point_spacing to make sure it goes to the edge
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
printit("Creating points in temp point file.")
with arcpy.da.InsertCursor(temp_points, ['SHAPE@']) as cursor:
    for point in pointlist:
        cursor.insertRow([point])

#%% Create unit list variable based on order of units 
printit("Creating list of units from top to bottom.")
unitlist = []
with arcpy.da.SearchCursor(unitlist_table, ['MapUnit']) as cursor:
    for row in cursor:
        unit = row [0]
        unitlist.append(unit)
        
printit("Unitlist is {0}.".format(unitlist))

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

#%% Loop through unit list and clip temp points with unit mask
arcpy.env.overwriteOutput = True

printit("Clipping points to unit masks.")
for unit in unitlist:
    printit("Working on {0}.".format(unit))
    where_clause = "{0}='{1}'".format(unit_field, unit)
    #select unit mask polygons that have current unit in the unit field
    mask_lyr = "mask_lyr" + unit
    arcpy.management.MakeFeatureLayer(unit_masks, mask_lyr, where_clause)
    
    #clip temp points to mask and save
    out_fc = os.path.join(temp_location, unit + "_control_points")
    arcpy.analysis.Clip(temp_points, mask_lyr, out_fc)
    
    #calculate unit field
    arcpy.management.CalculateField(out_fc, 'MapUnit', "'{0}'".format(unit))
    #delete temporary mask layer
    arcpy.management.Delete(mask_lyr)


#%% Merge all control points files together
arcpy.env.overwriteOutput = True
#list all files
printit("Listing all point files in temporary storage.")
arcpy.env.workspace = temp_location
temp_pt_filenames = arcpy.ListFeatureClasses("*_control_points")
temp_pt_files = []
for fc in temp_pt_filenames:
    path = os.path.join(temp_location, fc)
    temp_pt_files.append(fc)

#merge them together
printit("Merging temporary point files into a single file.")
arcpy.management.Merge(temp_pt_files, output_fc_top)

#%% Add working surface field. This is used later to store working surface elevation

printit("Adding working surface field to points.")
arcpy.management.AddField(output_fc_top, "surf_elevation", "FLOAT")

#%% Make a duplicate copy for base control points

printit("Making a copy for base control points.")
arcpy.conversion.FeatureClassToFeatureClass(output_fc_top, sandmodel_gdb, 'points_control_base')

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
