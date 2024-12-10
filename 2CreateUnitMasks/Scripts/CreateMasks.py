#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Create Unit Masks
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: November 2022
'''
This script will create masks for quaternary units. It will buffer mapview
stratlines with user-defined overlap in between the lines. Buffered polygons
will be smoothed in between the lines, but will match stratlines exactly
along cross section lines. User can choose to merge surficial polygons
within the automated tool, or merge surficial polygons manually after tool
completes.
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


# Define file exists function and field exists function

def FileExists(file):
    if not arcpy.Exists(file):
        printerror("!!ERROR!!: {0} does not exist.".format(os.path.basename(file)))
    
def FieldExists(dataset, field_name):
    if field_name in [field.name for field in arcpy.ListFields(dataset)]:
        return True
    else:
        printerror("!!ERROR!!: {0} field does not exist in {1}."
                .format(field_name, os.path.basename(dataset)))

#%% 2 Set parameters to work in testing and compiled geopocessing tool

if (len(sys.argv) > 1):
    #variable = arcpy.GetParameterAsText(0)
    mapview_stratlines = arcpy.GetParameterAsText(0)
    out_fc = arcpy.GetParameterAsText(1)
    scratch_folder = arcpy.GetParameterAsText(2)
    overlap = int(arcpy.GetParameterAsText(3)) #meters
    xs_spacing = int(arcpy.GetParameterAsText(4)) #meters
    smooth_tol = int(arcpy.GetParameterAsText(5))
    merge_sgpg = arcpy.GetParameter(6) #boolean
    sgpg = arcpy.GetParameterAsText(7)
    delete_temp_files = arcpy.GetParameter(8) #boolean
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    mapview_stratlines = r'D:\TIN_SandModel_Programming\Testing112122\unit_masks.gdb\stratlines_mapview' #stratlines in map view
    out_fc = r'D:\TIN_SandModel_Programming\Testing112122\unit_masks.gdb\script_test_2' #output file
    scratch_folder = r'D:\TIN_SandModel_Programming\Testing112122\scratch' #folder for saving temp gdb and files
    overlap = 10 #amoung of overlap between cross section lines in meters
    xs_spacing = 1000 #cross section spacing in meters
    smooth_tol = 750 #PAEK smoothing tolerance
    merge_sgpg = False #boolean value, true to merge surficial polygons at the end, False to do it manually afterwards
    sgpg = r'D:\TIN_SandModel_Programming\Testing112122\unit_masks.gdb\sgpg' #surficial polygons, optional if merging manually
    delete_temp_files = False #boolean, true to delete temporary files, false to keep them
    printit("Variables set with hard-coded parameters for testing.")

#%% 3 Data QC

#check that mapview stratlines have unit field
FieldExists(mapview_stratlines, 'MapUnit')

#check that unit names in sgpg match unit names in mapview stratlines if user wants to merge sgpg
if merge_sgpg == True:
    printit("Checking that units in sgpg match stratline units.")
    #first check that sgpg unit field exists, bc it must match mapview field name for merge to work
    FieldExists(sgpg, 'MapUnit')
    
    #create empty lists to populate with units
    sgpg_unitlist = []
    stratline_unitlist = []
    
    #populate sgpg unit list
    with arcpy.da.SearchCursor(sgpg, ['MapUnit']) as cursor:
        for row in cursor:
            unit = row[0]
            if unit not in sgpg_unitlist:
                sgpg_unitlist.append(unit)
    
    #populate stratline unit list
    with arcpy.da.SearchCursor(mapview_stratlines, ['MapUnit']) as cursor:
        for row in cursor:
            unit = row[0]
            if unit not in stratline_unitlist:
                stratline_unitlist.append(unit)
    
    #set boolean mismatch variable to default at false
    mismatch = False
    for unit in sgpg_unitlist:
        if unit not in stratline_unitlist:
            mismatch = True
            printwarning("!!WARNING!! Unit {0} is in sgpg file but not in mapview stratlines. Polygons will not be dissolved together.".format(unit))
    #print message if units all match
    if mismatch == False:
        printit("Good, unit names in sgpg and stratlines match.")
            
#%% 4 Set spatial reference based on mapview stratlines

spatialref = arcpy.Describe(mapview_stratlines).spatialReference
if spatialref.name == "Unknown":
    printerror("!!ERROR!!: {0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(mapview_stratlines)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(mapview_stratlines)))

#%% 5 Create scratch gdb

scratch_gdb = os.path.join(scratch_folder, "scratch_cm.gdb")
arcpy.env.overwriteOutput = True

#if scratch gdb already exists, print overwrite message
if arcpy.Exists(scratch_gdb):
    printit("Scratch gdb already exists. Tool will overwrite gdb.")

arcpy.management.CreateFileGDB(scratch_folder, "scratch_cm.gdb")

#%% 6 set two buffer distances based on xs spacing and overlap defined in parameters 

buff_1 = int(xs_spacing / 10)
buff_2 = int((xs_spacing / 2 ) + overlap)

#define filenames for temp outputs
buff_1_filename = "buff_" + str(buff_1)
buff_1_fc = os.path.join(scratch_gdb, buff_1_filename)

buff_2_filename = "buff_" + str(buff_2)
buff_2_fc = os.path.join(scratch_gdb, buff_2_filename)

#%% 7 Buffer mapview stratlines at narrow (buff_1) and wide (buff_2) distance and dissolve by unit

printit("Buffering mapview stratlines at {0} and {1} meters.".format(buff_1, buff_2))
arcpy.analysis.Buffer(mapview_stratlines, buff_1_fc, buff_1, '', 'FLAT', 'LIST', 'MapUnit')
arcpy.analysis.Buffer(mapview_stratlines, buff_2_fc, buff_2, '', 'FLAT', 'LIST', 'MapUnit')

#%% 8 Smooth wide buffer

printit("Smoothing wide buffer.")
buff_2_smooth_filename = buff_2_filename + "_smooth"
buff_2_smooth = os.path.join(scratch_gdb, buff_2_smooth_filename)

arcpy.cartography.SmoothPolygon(buff_2_fc, buff_2_smooth, 'PAEK', smooth_tol)

#%% 9 Erase smoothed buffer with buff 1 to remove smoothed area along stratline

printit("Erasing smoothed polygons along cross section lines.")
buff_2_erase_filename = buff_2_filename + "_erase"
buff_2_erase = os.path.join(scratch_gdb, buff_2_erase_filename)

arcpy.analysis.Erase(buff_2_smooth, buff_1_fc, buff_2_erase)

#%% 10 Merge erased buff2 with buff1

printit("Merging erased polygons with narrow buffer.")
buff_merge = os.path.join(scratch_gdb, 'buff_merge')
arcpy.management.Merge([buff_1_fc, buff_2_erase], buff_merge)

#%% 11 Dissolve by unit and save as output fc if merge_sgpg == False

printit("Dissolving polygons by unit.")
if merge_sgpg == True:
    buff_diss = os.path.join(scratch_gdb, 'buff_diss')
elif merge_sgpg == False:
    buff_diss = out_fc

arcpy.management.Dissolve(buff_merge, buff_diss, 'MapUnit', '', 'SINGLE_PART')

#%% 12 Merge and dissolve with sgpg if merge_sgpg === True

if merge_sgpg == True:
    printit("Merging with sgpg and dissolving by unit.")
    sgpg_merge = os.path.join(scratch_gdb, 'sgpg_merge')
    arcpy.management.Merge([sgpg, buff_diss], sgpg_merge)
    arcpy.management.Dissolve(sgpg_merge, out_fc, 'MapUnit', '', 'SINGLE_PART')

#%% 13 Delete scratch gdb
if delete_temp_files == True:
    printit("Deleting scratch gdb.")
    try: arcpy.management.Delete(scratch_gdb)
    except: printit("Unable to delete scratch gdb {0}".format(scratch_gdb))

#%% 14 Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))