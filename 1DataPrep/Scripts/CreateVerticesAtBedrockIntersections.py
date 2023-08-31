#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Create Vertices at Bedrock Intersections
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: July 2022, Updated November 2022
'''
This script is used to create vertices on cross section stratigraphy lines where
they intersect bedrock topography profiles. This is important to make sure
sand model surfaces honor the cross section data, and don't create gaps above
the bedrock surface. The script requires 2 input files: bedrock profiles and
strat lines, each in the stacked display.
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
    #else: printit("{0} found.".format(os.path.basename(file)))
    
def FieldExists(dataset, field_name):
    if field_name in [field.name for field in arcpy.ListFields(dataset)]:
        return True
    else:
        printerror("!!ERROR!!: {0} field does not exist in {1}."
                .format(field_name, os.path.basename(dataset)))

#%% 2 Set parameters to work in testing and compiled geopocessing tool

if (len(sys.argv) > 1):
    # parameters retrieved by geoprocessing tool
    sandmodel_gdb = arcpy.GetParameterAsText(0)
    scratch_location = arcpy.GetParameterAsText(1) #folder, not gdb
    delete_temp_files = arcpy.GetParameter(2)
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    sandmodel_gdb = r'D:\TIN_SandModel_Programming\Testing111522\SandModeling_TIN.gdb' #TIN sand modeling gdb
    scratch_location = r'D:\TIN_SandModel_Programming\Testing111522\scratch' #scratch folder for creating temp files
    delete_temp_files = False #boolean, true to delete temp files, false to keep them
    printit("Variables set with hard-coded parameters for testing.")

#%% 3 Additional parameters and check that they exist
bedrock_profiles = os.path.join(sandmodel_gdb, 'profiles_bedtopo')
stratlines = os.path.join(sandmodel_gdb, 'all_strat')
output_file = os.path.join(sandmodel_gdb, 'all_strat_vertices')

FileExists(bedrock_profiles)
FileExists(stratlines)

#create scratch gdb
scratch_gdb = os.path.join(scratch_location, "scratch_vp.gdb")
arcpy.management.CreateFileGDB(scratch_location, "scratch_vp.gdb")

#%% 4 List fields in stratline file (for join later)

printit("Listing fields in stratline file.")

fields_list_raw = arcpy.ListFields(stratlines)
fields_list = []
for field in fields_list_raw:
    name = field.name
    fields_list.append(name)

#remove unnecessary/redundant fields from list
fields_no_join = ['OBJECTID', 'Shape', 'preLen', 'postLen', 'SHAPE_Leng', "Shape_Le_1", "Shape_Length", "SHAPE_Length_1", "mn_et_id_1"]

for field in fields_no_join:
    if field in fields_list:
        fields_list.remove(field)

#%% 5 Add and calculate unique ID field in stratlines (for join later)
arcpy.env.overwriteOutput = True
printit("Calculating unique ID field in stratline file to correctly join fields.")

#add the field if it doesn't already exist
if "unique_id" not in [field.name for field in arcpy.ListFields(stratlines)]:
    arcpy.management.AddField(stratlines, "unique_id", 'LONG')

arcpy.management.CalculateField(stratlines, 'unique_id', "!OBJECTID!")

#%% 6 Merge stratlines with bedrock lines to generate vertices

printit("Merging stratlines with bedrock lines.")

#use feature to line to merge together and generate vertices at bedrock/stratline intersections
merge_file = os.path.join(scratch_gdb, "feature_to_line_temp")
arcpy.management.FeatureToLine([stratlines, bedrock_profiles], merge_file)

#%% 7 Dissolve by uniqueid, without creating multipart features. 

printit("Dissolving by unique_id.")
arcpy.management.Dissolve(merge_file, output_file, 'unique_id', '', 'SINGLE_PART')

#%% 8 Join fields based on unique ID

printit("Joining fields from input stratline file to output.")
arcpy.management.JoinField(output_file, 'unique_id', stratlines, 'unique_id', fields_list)

#%% 9 Update cursor and delete all features with 0 in unique ID field (these are the bedrock lines)

printit("Deleting bedrock lines from output based on unique_id.")
with arcpy.da.UpdateCursor(output_file, ['unique_id']) as cursor:
    for row in cursor:
        uniqueid = row[0]
        if uniqueid == 0:
            cursor.deleteRow()

#%% 10 Delete temporary files and fields
if delete_temp_files == True:
    printit("Deleting temporary files and fields.")
    
    try:
        arcpy.management.Delete(scratch_gdb)
    except:
        printit("Unable to delete scratch gdb ({0}).".format(scratch_gdb))
        
    try:
        arcpy.management.DeleteField(output_file, 'unique_id', "DELETE_FIELDS")
    except:
        printit("Unable to delete unique_id field from output.")

#%% 11 Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))