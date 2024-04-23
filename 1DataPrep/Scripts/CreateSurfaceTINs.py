#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Create Surface TINs
# Coded by Sarah Francis, Minnesota Geological Survey
# Created Date: August 2022
'''
This script converts surface and bedrock rasters to TINs.
'''

#%% 1 Import modules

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

# Define functions

def FileExists(file):
    if not arcpy.Exists(file):
        printerror("!!ERROR!!: {0} does not exist.".format(os.path.basename(file)))    

def FieldExists(dataset, field_name):
    if field_name in [field.name for field in arcpy.ListFields(dataset)]:
        return True
    else:
        printerror("Error: {0} field does not exist in {1}."
                .format(field_name, os.path.basename(dataset)))

#Record and print tool start time

toolstart = datetime.datetime.now()
printit('Tool started at {0}'.format(toolstart))

#%% 2 Set parameters to work in testing and compiled geopocessing tool

if (len(sys.argv) > 1):
    #parameters retrieved by geoprocessing tool
    surf_topo = arcpy.GetParameterAsText(0)
    bed_topo = arcpy.GetParameterAsText(1)
    output_location = arcpy.GetParameterAsText(2)
    offset_allowed = int(arcpy.GetParameterAsText(3))
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    surf_topo = r'D:\DakotaSandModel\TINmodel_100422\SandModeling_TIN.gdb\topo_grid_surface' #surface topography raster
    bed_topo = r'D:\DakotaSandModel\TINmodel_100422\SandModeling_TIN.gdb\topo_grid_bedrock' #bedrock topography raster
    output_location = r'D:\DakotaSandModel\TINmodel_100422' #folder for storing output TINs
    offset_allowed = 2 #maximum vertical difference between input raster and output TIN
    printit("Variables set with hard-coded parameters for testing.")

#%% 3 Create surface and bedrock TINs

surf_tin = os.path.join(output_location, "surface_TIN")
bed_tin = os.path.join(output_location, "bedrock_TIN")

printit("Working on surface TIN.")
arcpy.ddd.RasterTin(surf_topo, surf_tin, offset_allowed, 1000000000, 1)
printit("Working on bedrock TIN.")
arcpy.ddd.RasterTin(bed_topo, bed_tin, offset_allowed, 1000000000, 1)
         
#%% 4 Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))