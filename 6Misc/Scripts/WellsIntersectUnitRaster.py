#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Wells Intersect Unit Raster
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: August 2025
'''
This script identifies all wells that intersect a given unit raster top.
'''

# %% 
# #1 Import modules and define functions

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
        
def FieldExists(dataset, field_name):
    if field_name in [field.name for field in arcpy.ListFields(dataset)]:
        return True
    else:
        printerror("!!ERROR!!: {0} field does not exist in {1}."
                .format(field_name, os.path.basename(dataset)))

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
    wwpt = arcpy.GetParameterAsText(0) 
    elevation_field = arcpy.GetParameterAsText(1) 
    depth_field = arcpy.GetParameterAsText(2) 
    raster_top = arcpy.GetParameterAsText(3) 
    wwpt_out = arcpy.GetParameterAsText(4) 
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    wwpt = r'D:\WellsEndInRasterScripting\WellsEndInRasterScripting.gdb\wwpt'
    elevation_field = 'elevation'
    depth_field = 'depth_drll'
    raster_top = r'D:\PipestoneSandModel\Final_Data_Prep\unclipped_data\finalgrids.gdb\qo4_top'
    wwpt_out = r'D:\WellsEndInRasterScripting\WellsEndInRasterScripting.gdb\wwpt_q04_top'
    printit("Variables set with hard-coded parameters for testing.")


# %%
# 3 Record raster value at wwpt locations
arcpy.env.overwriteOutput = True
out_gdb = os.path.dirname(wwpt_out)
wwpt_temp = os.path.join(out_gdb, "wwpt_temp")
printit("Making temporary wwpt file {0}".format(wwpt_temp))
arcpy.sa.ExtractValuesToPoints(wwpt, raster_top, wwpt_temp)

# %%
# 4 Calculate bottom elevation of each well
# delete well points that are null elevation or null depth drilled
#make temp feature layer with points to be deleted
printit("Deleting temporary well points that are NULL in elevation or depth field.")
wwpt_temp_lyr = 'wwpt_temp_lyr'
where_clause = "{0} IS NULL OR {1} IS NULL".format(elevation_field, depth_field)
arcpy.management.MakeFeatureLayer(wwpt_temp, wwpt_temp_lyr, where_clause)
#delete features in the feature layer
arcpy.management.DeleteFeatures(wwpt_temp_lyr)
#feature layer has nothing in it now, delete the layer
arcpy.management.Delete(wwpt_temp_lyr)

#add elevation of the bottom of the well field
printit("Adding and calculating elevation of the bottom of the well field.")
arcpy.management.AddField(wwpt_temp, 'elevation_bottom', "LONG")
#calculate to equal elevation - depth drilled
expression = "!{0}! - !{1}!".format(elevation_field, depth_field)
arcpy.management.CalculateField(wwpt_temp, 'elevation_bottom', expression)

# %%
# 5 Export new well point file where the unit raster top elevation
#is in between the top and bottom of the well
printit("Exporting well points that intersect the input raster.")
raster_top_field = "RASTERVALU"
elevation_bottom_field = "elevation_bottom"
where_clause = "{0} < {1} AND {0} > {2}".format(raster_top_field, elevation_field, elevation_bottom_field)
arcpy.conversion.ExportFeatures(wwpt_temp, wwpt_out, where_clause)

# %%
#6 Delete temporary file
try:
    arcpy.management.Delete(wwpt_temp)
except:
    printit("Unable to delete temporary file {0}. Delete manually if desired.".format(wwpt_temp))
