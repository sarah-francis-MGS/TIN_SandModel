#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Correct Masks for Surficial Geology
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: April 2024
'''
This script will correct unit masks for surficial geology.
It will erase unit mask areas that exist where underlying
surficial units are in the surficial geology file. This 
removes mask areas where overlying units should not exist.
'''

# %%
# 1 Import modules and define functions

import arcpy
import os
import numpy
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
#%% 2 Set parameters to work in testing and compiled geopocessing tool

if run_location == "Pro":
    #variable = arcpy.GetParameterAsText(0)
    unit_masks = arcpy.GetParameterAsText(0)
    #unit_masks_unit_field = arcpy.GetParameterAsText(1)
    sgpg = arcpy.GetParameterAsText(1)
    #sgpg_unit_field = arcpy.GetParameterAsText(3)
    unitlist_table = arcpy.GetParameterAsText(2)
    out_fc = arcpy.GetParameterAsText(3)
    scratch_folder = arcpy.GetParameterAsText(4)
    delete_temp_files = arcpy.GetParameter(5) #boolean, true to delete temporary files, false to keep them

    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    unit_masks = r'D:\TCAAP_Sand_Model\041924\unit_masks.gdb\unit_masks_1'
    #unit_masks_unit_field = 'unit'
    sgpg = r'D:\TCAAP_Sand_Model\041924\unit_masks.gdb\sgpg'
    #sgpg_unit_field = 'unit'
    unitlist_table = r'D:\TCAAP_Sand_Model\041924\SandModeling_TIN.gdb\unitlist'
    out_fc = r'D:\TCAAP_Sand_Model\041924\unit_masks.gdb\mask_corr_test'
    scratch_folder = r'D:\TCAAP_Sand_Model\041924\scratch'
    delete_temp_files = False #boolean, true to delete temporary files, false to keep them
    printit("Variables set with hard-coded parameters for testing.")

#%% 
#3 Data QC

#check that unit names in sgpg match unit names in masks
FieldExists(unit_masks, "MapUnit")
FieldExists(sgpg, "MapUnit")
unit_masks_unit_field = "MapUnit"
sgpg_unit_field = "MapUnit"

printit("Checking that units in sgpg match mask units.")

#create empty lists to populate with units
sgpg_unitlist = []
mask_unitlist = []

#populate sgpg unit list
with arcpy.da.SearchCursor(sgpg, [sgpg_unit_field]) as cursor:
    for row in cursor:
        unit = row[0]
        if unit not in sgpg_unitlist:
            sgpg_unitlist.append(unit)

#populate mask unit list
with arcpy.da.SearchCursor(unit_masks, [unit_masks_unit_field]) as cursor:
    for row in cursor:
        unit = row[0]
        if unit not in mask_unitlist:
            mask_unitlist.append(unit)

#set boolean mismatch variable to default at false
mismatch = False
for unit in sgpg_unitlist:
    if unit not in mask_unitlist:
        mismatch = True
        printwarning("!!WARNING!! Unit {0} is in sgpg file but not in unit masks.".format(unit))
#print message if units all match
if mismatch == False:
    printit("Good, unit names in sgpg and unit masks match.")

#%% 
#4 Set spatial reference based on sgpg

spatialref = arcpy.Describe(sgpg).spatialReference
if spatialref.name == "Unknown":
    printerror("!!ERROR!!: {0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(sgpg)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(sgpg)))

#%% 
#5 Create scratch gdb

scratch_gdb = os.path.join(scratch_folder, "scratch_cmsg.gdb")
arcpy.env.overwriteOutput = True

#if scratch gdb already exists, print overwrite message
if arcpy.Exists(scratch_gdb):
    printit("Scratch gdb already exists. Tool will overwrite gdb.")

arcpy.management.CreateFileGDB(scratch_folder, "scratch_cmsg.gdb")

#%% 
#6 Create unitlist from unitlist table
printit("Creating list of units top to bottom.")
unitlist = []
with arcpy.da.SearchCursor(unitlist_table, ['MapUnit']) as cursor:
    for row in cursor:
        unit = row [0]
        unitlist.append(unit)

printit("Unitlist is {0}".format(unitlist))

#%% 
#7 Check that unit list and masks file match
printit("Checking that unit list and unit masks have the same units.")

for unit in unitlist:
    if unit not in mask_unitlist:
        printwarning("!!WARNING!!: unit {0} is unit list table but not in the mask file.".format(unit))
        
for unit in mask_unitlist:
    if unit not in unitlist:
        printwarning("!!WARNING!!: unit {0} is in mask file but not in the unit list table.".format(unit))

#%%
# 8Create unit list for only surficial units
surface_unitlist = []
for unit in unitlist:
    if unit in sgpg_unitlist:
        surface_unitlist.append(unit)

printit("Surface unitlist is {0}".format(surface_unitlist))

#%%
# 9 create temp copy of sgpg
#polygons will be sequentially deleted from this file as the loop moves through the list
sgpg_temp = os.path.join(scratch_gdb, "sgpg_temp")
arcpy.conversion.ExportFeatures(sgpg, sgpg_temp)

#%%
# 10 create blank output masks file and add fields based on existing fields in unit masks
out_path = os.path.dirname(out_fc)
out_name = os.path.basename(out_fc)
printit("Creating output feature class {0}.".format(out_fc))
arcpy.management.CreateFeatureclass(out_path, out_name, 'POLYGON', unit_masks, '', '', spatialref)

#%%
# 11 loop through surface units from top top to bottom
#for each unit, delete the sgpg polygons from the temp file for that unit
#then, use the temp sgpg polygons to erase portions of the mask with underlying units at the surface
#create a temp output mask file as the output from the erase
#append the temp output mask to the main output file

#make a feature layer of the temp sgpg
sgpg_temp_lyr = "sgpg_temp_lyr"
arcpy.management.MakeFeatureLayer(sgpg_temp, sgpg_temp_lyr)

printit("Correcting surface units with surficial geology.")
for unit in surface_unitlist:
    printit("Working on {0}.".format(unit))
    where_clause = "{0}='{1}'".format(sgpg_unit_field, unit)
    #select sgpg polygons that have current unit in the unit field
    arcpy.management.SelectLayerByAttribute(sgpg_temp_lyr, '', where_clause)
    #delete selected current unit polygons from temp sgpg
    arcpy.management.DeleteFeatures(sgpg_temp_lyr)
    #clear selection
    arcpy.management.SelectLayerByAttribute(sgpg_temp_lyr, 'CLEAR_SELECTION')
    #make feature layer of current unit mask
    where_clause = "{0}='{1}'".format(unit_masks_unit_field, unit)
    mask_lyr = "mask_lyr" + unit
    arcpy.management.MakeFeatureLayer(unit_masks, mask_lyr, where_clause)
    #use the temp sgpg file to erase portions of the current unit mask
    temp_mask_path = os.path.join(scratch_gdb, unit + "_mask_temp")
    arcpy.analysis.Erase(mask_lyr, sgpg_temp_lyr, temp_mask_path)
    #append features from temp mask file to output mask file
    arcpy.management.Append(temp_mask_path, out_fc)
    #delete temporary mask layer
    arcpy.management.Delete(mask_lyr)


#%%
# 12 copy over subsurface unit masks
printit("Copying subsurface unit masks to the output.")
#make a list of subsurface units
sub_unitlist = []
for unit in unitlist:
    if unit not in sgpg_unitlist:
        sub_unitlist.append(unit)

printit("Subsurface units are {0}".format(sub_unitlist))

#make temporary feature layer of original unit masks
mask_temp_lyr = "mask_temp_lyr"
arcpy.management.MakeFeatureLayer(unit_masks, mask_temp_lyr)

#select each subsurface unit and append to the output feature class
for unit in sub_unitlist:
    printit("Working on {0}.".format(unit))
    where_clause = "{0}='{1}'".format(unit_masks_unit_field, unit)
    #select masks that have current unit in the unit field
    arcpy.management.SelectLayerByAttribute(mask_temp_lyr, '', where_clause)
    #append selected polygons to the output
    arcpy.management.Append(mask_temp_lyr, out_fc)

#delete temporary mask layer
arcpy.management.Delete(mask_temp_lyr)

#%% 13 Delete scratch gdb
if delete_temp_files == True:
    printit("Deleting scratch gdb.")
    try: arcpy.management.Delete(scratch_gdb)
    except: printit("Unable to delete scratch gdb {0}".format(scratch_gdb))

#%% 14 Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))

