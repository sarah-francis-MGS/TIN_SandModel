#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Flag Near Masks
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: April 2026
'''
This script will draw lines in between unit masks that are within a
distance threshold of each other. This is used to identify areas where
unit masks should be merged.
'''

# %%
# 1 Import modules and define functions

import arcpy
import os
import datetime

# Record tool start time
toolstart = datetime.datetime.now()

# Define print statement function for testing and compiled geoprocessing tool

def printit(message):
    arcpy.AddMessage(message)
    print(message)

def printwarning(message):
    arcpy.AddWarning(message)
    print(message)

def printerror(message):
    arcpy.AddError(message)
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

# Define function to check for geometry type

def correctGeometry(file, geometry1, geometry2):
    desc = arcpy.Describe(file)
    if not desc.shapeType == geometry1:
        if not desc.shapeType == geometry2:
            printerror("Error: {0} does not have {1} geometry.".format(os.path.basename(file), geometry1))
    #else: printit("{0} has {1} geometry.".format(os.path.basename(file), geometry))

# %%
# 2 Set parameters to work in testing and compiled geopocessing tool

# !!!!!!!!!!!!!!!!!!!!!!
#change the variable below if running in an IDE.
# MAKE SURE TO CHANGE BACK TO "PRO" WHEN FINISHED
#----------------------------------------------------------------
#run_location = "ide"
run_location = "Pro"
#----------------------------------------------------------------
#!!!!!!!!!!!!!!!!!!!!!!

if run_location == "Pro":
    #variable = arcpy.GetParameterAsText(0)
    masks = arcpy.GetParameterAsText(0) #output gdb
    distance_threshold = int(arcpy.GetParameter(1)) #meters
    temp_gdb = arcpy.GetParameterAsText(2)
    out_fc = arcpy.GetParameterAsText(3)
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    masks = r'D:\FaribaultSandModel\script_testing_041426\script_testing_041526.gdb\masks_040926_corr'
    distance_threshold = 150 #meters
    temp_gdb = r'D:\FaribaultSandModel\script_testing_041426\scratch2.gdb'
    out_fc = r'D:\FaribaultSandModel\script_testing_041426\testgptool.gdb\flagtooclose_1'
    printit("Variables set with hard-coded parameters for testing.")

#%%
spatialref = arcpy.Describe(masks).spatialReference
if spatialref.name == "Unknown":
    printit("{0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(masks)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(masks)))

#%% 
# 3 check for MapUnit field
FieldExists(masks, "MapUnit")

#%%
# 4 make temporary feature dataset for storing temp files
arcpy.env.overwriteOutput = True
arcpy.management.CreateFeatureDataset(temp_gdb, "FlagTooClose_temp")
temp_fd = os.path.join(temp_gdb, "FlagTooClose_temp")

printit("Making temporary feature dataset in scratch gdb.")

#explode multipart features
masks_explode = os.path.join(temp_gdb, "masks_explode_temp")
arcpy.management.MultipartToSinglepart(masks, masks_explode)

#%%
# 5 split up  masks by unit
printit("Splitting up masks by unit.")
arcpy.analysis.SplitByAttributes(masks_explode, temp_fd, ["MapUnit"])

#%%
# 6 list fc's in temp fd
printit("Making list of temporary mask files.")
arcpy.env.workspace = temp_gdb
masks_list = arcpy.ListFeatureClasses("", "", "FlagTooClose_temp")

#%%
# 7 for each unit, generate outputs
for mask_fc in masks_list:
    printit("Calculating distances and writing output. Working on {0}".format(mask_fc))
    #near table will find the closest polygon to each feature within the distance threshold
    #it will write attributes to the output that contain xy information for the point on the
    #feature itself, as well as the xy information for the point on the nearest feature
    #these attributes can be used to create points that are then connected as lines
    near_table = str(mask_fc) + "_near"
    arcpy.analysis.GenerateNearTable(mask_fc, mask_fc, near_table, distance_threshold, 'LOCATION', '', 'ALL', 1)
    #move on to next loop if the near table is blank
    near_result = arcpy.management.GetCount(near_table)
    near_count = int(near_result[0])
    if near_count == 0:
        printit("{0} has zero near features. Continuing to next unit.".format(mask_fc))
        continue
    #add connection number field and calculate to object ID.
    #this keeps track of which points go with each other for drawing the connecting lines.
    arcpy.management.CalculateField(near_table, "connection_num", "!OBJECTID!")
    #create from points file
    from_pts = str(mask_fc) + "_from_pts"
    arcpy.management.XYTableToPoint(near_table, from_pts, "FROM_X", "FROM_Y", '', spatialref)
    #create near points file
    to_pts = str(mask_fc) + "_to_pts"
    arcpy.management.XYTableToPoint(near_table, to_pts, "NEAR_X", "NEAR_Y", '', spatialref)
    #merge them together
    merge_pts = str(mask_fc) + "_merge_pts"
    arcpy.management.Merge([from_pts, to_pts], merge_pts)
    #points to line using the connection number attribute to show which points to connect to each other
    line_out = str(mask_fc) + "_lines"
    arcpy.management.PointsToLine(merge_pts, line_out, "connection_num", '', '','', "START", '')
    #add mapunit attribute
    mapunit = str(mask_fc)
    arcpy.management.CalculateField(line_out, "MapUnit", "'{0}'".format(mapunit))
    #delete identical geometry since many lines will be duplicated
    arcpy.management.DeleteIdentical(line_out, ["Shape"])

# %%
# 8 merge lines together save in output gdb
printit("Merging output into a single line file.")
#list line files
arcpy.env.workspace = temp_gdb
line_list = arcpy.ListFeatureClasses("*_lines", "")

arcpy.management.Merge(line_list, out_fc)

#%%
# 9 Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))
# %%
