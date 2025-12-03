#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Collect XYZ Points
# Coded by Sarah Francis, Minnesota Geological Survey
# Created Date: May 2022, Updated November 2025
'''
This script converts cross section unit information into map view points.
It creates a point at well locations everywhere a strat line crosses a well
stick line. It also creates a point at every strat line vertex. Final output
point file has unit, elevation, and source attribute information.
'''

#%% 
# 1 Import modules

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

# Record and print tool start time

toolstart = datetime.datetime.now()
printit('Tool started at {0}'.format(toolstart))

#%% 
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
    #parameters retrieved by geoprocessing tool
    output_location = arcpy.GetParameterAsText(0)
    xsln_file_orig = arcpy.GetParameterAsText(1) #mapview
    strat_all_orig = arcpy.GetParameterAsText(2) # stratlines drawn by geologist merged into one file with et_id and unit attributes
    lixpy_all_orig = arcpy.GetParameterAsText(3)
    lixpy_wellid_field = arcpy.GetParameterAsText(4)
    scratch_folder = arcpy.GetParameterAsText(5)
    delete_temp_gdb = arcpy.GetParameter(6)
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    output_location = r'D:\RedLake_SandModel\xyz_rescripting.gdb' #tin sand model gdb
    xsln_file_orig = r'D:\RedLake_SandModel\xyz_rescripting.gdb\xsln' #mapview cross sectino lines
    strat_all_orig = r'D:\RedLake_SandModel\xyz_rescripting.gdb\all_strat_vertices' # densified stratlines drawn by geologist merged into one file with et_id and unit attributes
    lixpy_all_orig = r'D:\RedLake_SandModel\xyz_rescripting.gdb\lixpys' # lixpy 2d polyLINES (no polygons)
    lixpy_wellid_field = 'wellid' 
    scratch_folder = r'D:\RedLake_SandModel\xyz_rescripting_scratch' #scratch folder
    delete_temp_gdb = False
    printit("Variables set with hard-coded parameters for testing.")

vertical_exaggeration = 50
county_relief = 700 #artibrary constant for stacked display

#%% 
# 3 Define field parameters and check that they exist

xsln_etid_field = 'et_id'
FieldExists(xsln_file_orig, xsln_etid_field)
FieldExists(xsln_file_orig, 'mn_et_id')

stratline_etid_field = 'et_id'
stratline_unit_field = 'MapUnit'
FieldExists(strat_all_orig, stratline_etid_field)
FieldExists(strat_all_orig, 'mn_et_id')
FieldExists(strat_all_orig, stratline_unit_field)

lixpy_etid_field = 'et_id'
#lixpy_wellid_field = 'wellid'
FieldExists(lixpy_all_orig, lixpy_etid_field)
FieldExists(lixpy_all_orig, 'mn_et_id')
FieldExists(lixpy_all_orig, lixpy_wellid_field)

#%% 
# 4 Create scratch workspace

scratch_gdb = os.path.join(scratch_folder, 'scratch_xyz.gdb')
arcpy.env.overwriteOutput = True
arcpy.management.CreateFileGDB(scratch_folder, 'scratch_xyz.gdb')

#%% 
# 5 Set mapview spatial reference based on xsln file

spatialref = arcpy.Describe(xsln_file_orig).spatialReference
if spatialref.name == "Unknown":
    printerror("!!ERROR!!: {0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(xsln_file_orig)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(xsln_file_orig)))

#%% 
# 6 Check to make sure stratline et_id and unit attributes are populated

# count variables to record number of empty attributes
no_etid_count = 0
no_mnetid_count = 0
no_unit_count = 0

with arcpy.da.SearchCursor(strat_all_orig, [stratline_etid_field, stratline_unit_field, 'mn_et_id']) as cursor:
    for row in cursor:
        etid = row[0].strip() #strip off spaces in attribute
        unit = row[1].strip() #strip off spaces in attribute
        mn_etid = row[2].strip() #strip off spaces in attribute
        if etid == '':
            no_etid_count += 1
        if etid is None: #check for null value too
            no_etid_count += 1
        if mn_etid == '':
            no_mnetid_count += 1
        if mn_etid is None: #check for null value too
            no_mnetid_count += 1
        if unit == '':
            no_unit_count += 1
        if unit is None: #check for null value too
            no_unit_count += 1
        
if no_etid_count > 0:
    printwarning("!!WARNING!!: {0} lines in stratline do not have an et_id attribute. Mapview lines will not be created for these lines.".format(no_etid_count))
if no_mnetid_count > 0:
    printwarning("!!WARNING!!: {0} lines in stratline do not have an mn_et_id attribute. Mapview lines will not be created for these lines.".format(no_etid_count))
if no_unit_count > 0:
    printwarning("!!WARNING!!: {0} lines in stratline do not have a unit attribute. Lines will be created but will have no associated unit.".format(no_unit_count))

if no_etid_count == 0 and no_mnetid_count == 0 and no_unit_count == 0:
    printit("Good: all mn_et_id and stratline attributes are populated.")

#%% 
# 7 Check that inputs have necessary fields

FieldExists(lixpy_all_orig, "x_coord")
FieldExists(lixpy_all_orig, "y_coord")

#%%
#  8 Define field type for lixpy attribute field

#Get field type for lixpy well id field
lixpy_wellid_field_type = [f.type for f in arcpy.ListFields(lixpy_all_orig) if f.name == lixpy_wellid_field][0]

#define field type for output well id field
if lixpy_wellid_field_type == 'String':
    new_lixpy_wellid_field_type = 'TEXT'
elif lixpy_wellid_field_type == 'Double':
    new_lixpy_wellid_field_type = 'DOUBLE'
elif lixpy_wellid_field_type == 'Integer':
    new_lixpy_wellid_field_type = 'LONG'
    
#%% 
# 9 Create points at lixpy/stratline intersections
printit("Creating points at lixpy stratline intersections.")
lixpy_stratline_intersect_multi = os.path.join(scratch_gdb, 'lixpy_stratline_intersect_multi')
arcpy.analysis.Intersect([lixpy_all_orig, strat_all_orig], lixpy_stratline_intersect_multi, 'NO_FID', '', 'POINT')

lixpy_stratline_intersect = os.path.join(scratch_gdb, 'lixpy_stratline_intersect')
arcpy.management.MultipartToSinglepart(lixpy_stratline_intersect_multi, lixpy_stratline_intersect)

#%% 
# 10 Clean up and add attributes to lixpy intersect points
printit("Cleaning up attribute fields.")
lixpy_keep_fields = [[stratline_etid_field, 'TEXT'],['mn_et_id', 'TEXT'],[stratline_unit_field, 'TEXT'],[lixpy_wellid_field, new_lixpy_wellid_field_type],["x_coord"], ["y_coord"]]
arcpy.management.DeleteField(lixpy_stratline_intersect, lixpy_keep_fields, "KEEP_FIELDS")

printit("Adding source attribute to lixpy stratline intersection points.")
arcpy.management.AddField(lixpy_stratline_intersect, 'source', 'TEXT')
arcpy.management.CalculateField(lixpy_stratline_intersect, 'source', "'well intersects stratline'")

#add and calculate numeric mn_et_id field
arcpy.management.AddField(lixpy_stratline_intersect, 'mn_et_id_num', 'SHORT')
mn_et_id_expression = "int(!mn_et_id!)"
arcpy.management.CalculateField(lixpy_stratline_intersect, "mn_et_id_num", mn_et_id_expression)

#add field with stacked y coordinate
arcpy.management.CalculateGeometryAttributes(lixpy_stratline_intersect, [["stacked_y", "POINT_Y"]])

#%% 
# 11 Calculate real z elevation

#xy coordinates are mapview xy coordinates of the well
#z attribute is calculated using the stacked y coordinate attribute and the mn_et_id attribute.
printit("Calculating lixpy intersection points xyz in mapview.")
#calculate true elevation to put into z_feet attribute
arcpy.management.AddField(lixpy_stratline_intersect, 'z_feet', 'FLOAT')
elevation_expression = "((!stacked_y! - 23100000) /({0} * 0.3048) + (({1} * !mn_et_id_num!) / 0.3048))".format(vertical_exaggeration, county_relief)
arcpy.management.CalculateField(lixpy_stratline_intersect, 'z_feet', elevation_expression)

#we now have attributes in the temp file that represent the new geometry
#x_coord and y_coord are the xy coordinates of the well, which are the same as the xy coordinates of the output point
#the "z_feet" field contains the elevation attribute in feet

#later, we can use xy table to point to convert these to mapview points

#%% 
# 12 convert stratline vertices to points
printit("Converting stratline vertices to points.")
strat_pts = os.path.join(scratch_gdb, 'stratline_points_all')
#convert stratline vertices to points
arcpy.management.FeatureVerticesToPoints(strat_all_orig, strat_pts)

#%% 
# 13 Add fields to strat points and calculate geometry to attriubtes
printit("Adding source attribute to stratline vertex points and calculating geometry attributes.")

#add source fields
arcpy.management.AddField(strat_pts, 'source', 'TEXT')
arcpy.management.CalculateField(strat_pts, 'source', "'stratline vertex'")

#add and calculate numeric mn_et_id field
arcpy.management.AddField(strat_pts, 'mn_et_id_num', 'SHORT')
mn_et_id_expression = "int(!mn_et_id!)"
arcpy.management.CalculateField(strat_pts, "mn_et_id_num", mn_et_id_expression)

# add field with x coordinate (which is the same in stacked vs mapview) 
# and stacked y coordinate (which is used to calculate true elevation)
arcpy.management.CalculateGeometryAttributes(strat_pts, [["stacked_y", "POINT_Y"], ["x_coord", "POINT_X"]])

#%% 
# 14 Check xsln geometry and add y coordinate to attribute
# the y coordinate for each xsln is used to define the y coordinate
# for all points along that line

arcpy.management.AddField(xsln_file_orig, "y_coord", "DOUBLE")
printit("Checking xsln geometry.")
#loop through cross sections
with arcpy.da.UpdateCursor(xsln_file_orig, ['SHAPE@', xsln_etid_field, 'y_coord']) as xsln_cursor:
    for line in xsln_cursor:
        etid = line[1]
        #try to check that the xsln is straight east/west, not diagonal or zigzag
        pointlist = []
        for vertex in line[0].getPart(0):
            # List vertices in xsln
            xsln_y = vertex.Y
            pointlist.append(xsln_y)
        if len(pointlist) > 2:
            printit("Warning: xsln {0} has more than 2 vertices. It may not be straight East/West, and points might not convert correctly".format(etid))
        #throw an error if xsln is not straight east/west
        first_y = pointlist[0]
        last_y = pointlist[-1]
        if first_y != last_y:
            printerror("!!ERROR!!: xsln {0} vertices do not have the same y coordinate. Points will not plot correctly.".format(etid))
        #fill in xsln_y attribute using the y value for the line. Just use the first one because they should all be the same.
        # this value is later joined to strat points to define the y coordinate
        line[2] = first_y
        xsln_cursor.updateRow(line)

#%% 
# 15 Calculate mapview coordinates
#Join xsln_y attribute to strat points using et_id attribute
printit("Joining xsln y coordinate field to stratline vertices.")
arcpy.management.JoinField(strat_pts, xsln_etid_field, xsln_file_orig, xsln_etid_field, ["y_coord"])
#x coordinate stays the same as stacked view
#y coordinate is equal to the joined "xsln_y" attribute
#z_feet attribute is calculated with stacked_y and mn_et_id

printit("Calculating real elevation coordinate for stratline vertices.")
#calculate true elevation to put into z_feet attribute
arcpy.management.AddField(strat_pts, 'z_feet', 'FLOAT')
elevation_expression = "((!stacked_y! - 23100000) /({0} * 0.3048) + (({1} * !mn_et_id_num!) / 0.3048))".format(vertical_exaggeration, county_relief)
arcpy.management.CalculateField(strat_pts, 'z_feet', elevation_expression)

#we now have attributes in the temp file that represent the new geometry
#x_coord and y_coord are the mapview coordinates of the point
#the "z_feet" field contains the elevation attribute in feet

#%% 
# 16 Clean up fields in temp files
#add wellid field to strat points
printit("Cleaning up attribute fields.")
# add wellid field to strat points, even tho it will be null
# this keep schema consistent between the lixpy intersection
# points and the stratline points
arcpy.management.AddField(strat_pts, lixpy_wellid_field, new_lixpy_wellid_field_type)
#list fields that should be kept
keep_fields = [[stratline_etid_field],['mn_et_id'],["source"],[stratline_unit_field],[lixpy_wellid_field],["x_coord"],["y_coord"],["z_feet"]]
#from both strat points and lixpy intersection points, delete all fields except ones listed above
arcpy.management.DeleteField(lixpy_stratline_intersect, keep_fields, "KEEP_FIELDS")
arcpy.management.DeleteField(strat_pts, keep_fields, "KEEP_FIELDS")

#%% 
# 17 Export points to temporary tables
printit("Exporting points to temporary tables.")
strat_temp_table_name = "strat_pts_table"
strat_temp_table = os.path.join(scratch_gdb, strat_temp_table_name)
lixpy_temp_table_name = "lixpy_pts_table"
lixpy_temp_table = os.path.join(scratch_gdb, lixpy_temp_table_name)

arcpy.conversion.TableToTable(strat_pts, scratch_gdb, strat_temp_table_name)
arcpy.conversion.TableToTable(lixpy_stratline_intersect, scratch_gdb, lixpy_temp_table_name)
#merge them together
#since the schemas match, this should be straightforward
temp_table = os.path.join(scratch_gdb, "pts_table_merge")
arcpy.management.Merge([strat_temp_table, lixpy_temp_table], temp_table)

#%%
# 18 Table to point to create xsln points file
printit("Converting table to final xsln point file.")
final_output = os.path.join(output_location, "xsln_pts")
arcpy.env.overwriteOutput = True
arcpy.management.XYTableToPoint(temp_table, final_output, "x_coord", "y_coord", '', spatialref)

#%% 
# 19 Delete temporary files
if delete_temp_gdb:
    try: arcpy.management.Delete(scratch_gdb)
    except: printit("Unable to delete scratch gdb.")
         
#%% 20 Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))

