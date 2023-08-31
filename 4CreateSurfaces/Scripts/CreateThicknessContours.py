#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Create Thickness Contours
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: November 2022
'''
This script creates contour lines on the unit thickness rasters.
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
    final_grids_gdb = arcpy.GetParameterAsText(0)
    contour_interval = int(arcpy.GetParameterAsText(1))
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    final_grids_gdb = r'D:\TIN_SandModel_Programming\Testing111522\finalgrids.gdb'
    contour_interval = 20
    printit("Variables set with hard-coded parameters for testing.")

# %% create feature dataset for storing output lines
arcpy.env.overwriteOutput = True
printit("Creating thickness contour feature dataset in final grids gdb.")
out_fd = os.path.join(final_grids_gdb, 'thickness_contours')
if arcpy.Exists(out_fd):
    printit("Tool will overwrite the feature dataset that already exists.")

arcpy.management.CreateFeatureDataset(final_grids_gdb, 'thickness_contours')

#%% List thickness rasters

arcpy.env.workspace = final_grids_gdb
raster_list = arcpy.ListRasters("*thck")

#%% Make contour lines

for raster in raster_list:
    printit("Working on {0}".format(raster))
    out_fc_name = raster + "_ln"
    out_fc = os.path.join(out_fd, out_fc_name)
    arcpy.env.snapRaster = arcpy.sa.Raster(raster)
    arcpy.sa.Contour(raster, out_fc, contour_interval)

# %% Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))