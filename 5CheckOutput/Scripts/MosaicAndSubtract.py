#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Mosaic and Subtract
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: April 2022
'''
This script checks for gaps in the sand model. It sorts unit base rasters from
top to bottom by referencing the unit list table. Then, it mosaics the
rasters from top to bottom, preferrentially selecting the last values in 
overlapping areas. This raster is called "UnitMosaic" in the final grids gdb.
If there are no gaps, this raster should match the bedrock topography raster.
Finally, the script subtracts bedrock topography from the UnitMosaic raster so
the user can see where the gaps are, and how large they are. This raster is
called "subtracted" in the final grids gdb.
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


# %% set custom parameters

if (len(sys.argv) > 1):
    #set final grids gdb file path variable
    orig_gdb = arcpy.GetParameterAsText(0)
    sandmodel_gdb = arcpy.GetParameterAsText(1)
else:
    # hard-coded parameters used for testing
    orig_gdb = r'D:\DakotaSandModel\TINmodel_110122\finalgrids_adj.gdb'
    sandmodel_gdb = r'D:\DakotaSandModel\TINmodel_110122\SandModeling_TIN.gdb'

#%% Set additional parameters and check that they exist.

unitlist_table = os.path.join(sandmodel_gdb, 'unitlist')
bedtopo = os.path.join(sandmodel_gdb, 'topo_grid_bedrock')
surftopo = os.path.join(sandmodel_gdb, 'topo_grid_surface')
FileExists(unitlist_table)
FileExists(bedtopo)
FileExists(surftopo)

#set snap raster to statewide DEM for processing
snapraster = surftopo

#%% Create unit list

printit("Creating list of units.")
unitlist = []
with arcpy.da.SearchCursor(unitlist_table, ['MapUnit']) as cursor:
    for row in cursor:
        unit = row [0]
        unitlist.append(unit)

sorted_unit_list = unitlist

# %% Data QC
printit("Sorted unit list is below:")
printit(sorted_unit_list)

#create list of unit base rasters
printit("Creating unit base raster list.")
arcpy.env.workspace = orig_gdb
base_rasters_unordered = arcpy.ListRasters("*_base", "GRID")
printit("Unsorted unit base rasters is below:")
printit(base_rasters_unordered)

# %% Check that text file and raster gdb have the same units. They don't have to be sorted correctly yet.
arcpy.AddMessage("Checking to make sure unit list and raster gdb match.") 

match = True
while match == True:
    for unitname in sorted_unit_list:
        match = unitname + "_base" in base_rasters_unordered
        if match == False:
            printerror("!!ERROR!!: " + unitname + " in unitlist does not match raster gdb.") #add error
            break

        for raster in base_rasters_unordered:
            match = raster.replace('_base', '') in sorted_unit_list
            if match == False:
                break
                printerror("!!ERROR!!: " + raster + " in raster gdb does not match unitlist.") #add error
                
    if match == True:
        break
        
else: printerror("!!ERROR!!: Unit list and raster gdb do not match. Please edit to ensure there are no extra or missing units in either.") #add error     
        
if match == True:
    printit("Unit list and raster gdb units match.") 
    
# %% Check for duplicate units in raster gdb or unitlist
printit("Checking for duplicates in raster gdb and unitlist.") 

def duplicatecheck(list):
    if len(set(list)) == len(list):
        printit("There are no duplicates in unitlist or raster gdb.") 
    else:
        printerror("!!ERROR!!: Unit list or raster gdb has duplicates. Please edit to remove.") #add error
        
duplicatecheck(sorted_unit_list)
duplicatecheck(base_rasters_unordered)

# %% Sort base rasters into list

#make an empty list to add sorted rasters
printit("Sorting rasters based on unit list.") 
base_rasters_ordered = []

#iterate through unit list and add a raster to the empty list if it matches unit name in the txt file
for unitname in sorted_unit_list:
    for raster in base_rasters_unordered:
        exist = raster == unitname + "_base" 
        if exist == True:
            base_rasters_ordered.append(raster)

printit("Sorted unit base raster list from highest to lowest unit is below:") 
printit(base_rasters_ordered) 

# %% index raster list to full file paths and make them raster objects.
raster_path_list = []
for item in base_rasters_ordered:
    item = arcpy.sa.Raster(os.path.join(orig_gdb, item))
    raster_path_list.append(item)
  
printit("Raster objects indexed to file paths.")

# %% Mosaic rasters together from top to bottom and subtract from bedrock
printit("Creating raster mosaic from top to bottom.")
arcpy.env.overwriteOutput = True
arcpy.env.snapRaster = snapraster
printit("Rasters will be snapped to {0}".format(snapraster))

arcpy.management.MosaicToNewRaster(raster_path_list, orig_gdb,"UnitMosaic", "", "32_BIT_FLOAT", "", 1, "LAST", "LAST")
printit("Raster mosaic complete.")

#Make unit mosaic and bed topo into raster objects
unitmosaic = arcpy.sa.Raster(os.path.join(orig_gdb, "UnitMosaic"))
bedtopo = arcpy.sa.Raster(bedtopo)

#Subtract bedtopo from unit mosaics raster. Result should be zero.
subtractraster = unitmosaic - bedtopo
subtractraster.save(os.path.join(orig_gdb, "subtracted"))
printit("Subtracted raster complete. If everything worked correctly, subtracted raster should all be zero. You're a magician!")

# %% Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))
