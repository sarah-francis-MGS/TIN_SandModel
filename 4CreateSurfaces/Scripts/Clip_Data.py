#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Clip Grids and Contours
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: November 2023
'''
This script will clip raster grids and thickness contours
to the county boundary.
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
    county_boundary = arcpy.GetParameterAsText(0) #mapview county boundary
    grids_gdb = arcpy.GetParameterAsText(1) #final grids gdb with rasters and thickness contour feature dataset
    out_gdb = arcpy.GetParameterAsText(2)
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    county_boundary = r'D:\PipestoneSandModel\Final_Data_Prep\unclipped_data\SandModeling_TIN.gdb\county_boundary' #mapview county boundary
    grids_gdb = r'D:\PipestoneSandModel\Final_Data_Prep\unclipped_data\finalgrids.gdb' #final grids gdb with rasters and thickness contour feature dataset
    out_gdb = r'D:\PipestoneSandModel\Final_Data_Prep\clipped_data\Quaternary_grids.gdb'
    printit("Variables set with hard-coded parameters for testing.")


#%% 
# 3 Set spatial reference based on county boundary

spatialref = arcpy.Describe(county_boundary).spatialReference
if spatialref.name == "Unknown":
    printerror("{0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(county_boundary)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(county_boundary)))

#%%
# 4 define thickness contours fd and check that it exists
contour_fd_in = os.path.join(grids_gdb, 'thickness_contours')
FileExists(contour_fd_in)

#%%
# 5 Clip contours

#create feature dataset in output gdb
arcpy.management.CreateFeatureDataset(out_gdb, "thickness_contours", spatialref)
contour_fd_out = os.path.join(out_gdb, 'thickness_contours')
arcpy.env.workspace = contour_fd_in

#list contour files and clip them
contour_list = arcpy.ListFeatureClasses()
try:
    for contour in contour_list:
        printit("Clipping contour {0}".format(contour))
        contour_in = os.path.join(contour_fd_in, contour)
        contour_out = os.path.join(contour_fd_out, contour)
        arcpy.analysis.Clip(contour_in, county_boundary, contour_out)
except:
    printwarning("Warning: No contour lines clipped. Feature dataset inside of final grids may not exist with the correct name.")

#%%
# 6 Clip Rasters

#list rasters
arcpy.env.workspace = grids_gdb
rasters_list = arcpy.ListRasters()
printit("Clipping rasters. Time is {0}.".format(datetime.datetime.now().strftime("%X")))
#loop thru list and clip
for raster in rasters_list:
    printit("Clipping raster {0}".format(raster))
    in_raster = os.path.join(grids_gdb, raster)
    out_raster = os.path.join(out_gdb, raster)
    #clip raster, "NO_MAINTAIN_EXTENT" to ensure cell alignment is preserved
    #arcpy.management.Clip(in_raster, '', out_raster, county_boundary, '', "ClippingGeometry", "NO_MAINTAIN_EXTENT")
    #clip raster using county boundary
    arcpy.env.snapRaster = in_raster
    out_ras_result = arcpy.sa.ExtractByMask(in_raster, county_boundary, 'INSIDE')
    out_ras_result.save(out_raster)


# %% Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))
