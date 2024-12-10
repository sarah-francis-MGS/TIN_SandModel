#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Collect XYZ Points
# Coded by Sarah Francis, Minnesota Geological Survey
# Created Date: May 2022, Updated November 2022
'''
This script converts cross section unit information into map view points.
It creates a point at well locations everywhere a strat line crosses a well
stick line. It also creates a point at every strat line vertex. Final output
point file has unit, elevation, and source attribute information.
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

# Record and print tool start time

toolstart = datetime.datetime.now()
printit('Tool started at {0}'.format(toolstart))

#%% 2 Set parameters to work in testing and compiled geopocessing tool

if (len(sys.argv) > 1):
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
    output_location = r'D:\TIN_SandModel_Programming\Testing111522\SandModeling_TIN.gdb' #tin sand model gdb
    xsln_file_orig = r'' #mapview cross sectino lines
    strat_all_orig = r'' # densified stratlines drawn by geologist merged into one file with et_id and unit attributes
    lixpy_all_orig = r'' # lixpy 2d polyLINES (no polygons)
    lixpy_wellid_field = ''
    scratch_folder = r'D:\TIN_SandModel_Programming\Testing111522\scratch' #scratch folder
    delete_temp_gdb = False
    printit("Variables set with hard-coded parameters for testing.")

vertical_exaggeration = 50
county_relief = 700 #artibrary constant for stacked display

#%% 3 Define field parameters and check that they exist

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

#%% 4 Create scratch workspace

scratch_gdb = os.path.join(scratch_folder, 'scratch_xyz.gdb')
arcpy.management.CreateFileGDB(scratch_folder, 'scratch_xyz.gdb')

#%% 5 Set mapview spatial reference based on xsln file

spatialref = arcpy.Describe(xsln_file_orig).spatialReference
if spatialref.name == "Unknown":
    printerror("!!ERROR!!: {0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(xsln_file_orig)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(xsln_file_orig)))

#%% 6 Check to make sure stratline et_id and unit attributes are populated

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

#%% 7 Check that inputs have necessary fields

FieldExists(lixpy_all_orig, "x_coord")
FieldExists(lixpy_all_orig, "y_coord")

#%% 8 Define field type for lixpy attribute field

#Get field type for lixpy well id field
lixpy_wellid_field_type = [f.type for f in arcpy.ListFields(lixpy_all_orig) if f.name == lixpy_wellid_field][0]

#define field type for output well id field
if lixpy_wellid_field_type == 'String':
    new_lixpy_wellid_field_type = 'TEXT'
elif lixpy_wellid_field_type == 'Double':
    new_lixpy_wellid_field_type = 'DOUBLE'
elif lixpy_wellid_field_type == 'Integer':
    new_lixpy_wellid_field_type = 'LONG'
    
#%% 9 Create output file and add fields

printit("Creating empty output file.")

arcpy.management.CreateFeatureclass(output_location, "xsln_pts", 'POINT', '', '', '', spatialref)
xsln_pts = os.path.join(output_location, 'xsln_pts')

# fields should be: unit, etid, z feet, source, and wellid
output_fields = [[stratline_etid_field, 'TEXT'], [stratline_unit_field, 'TEXT'],
                 ["z_feet", 'FLOAT'], ['source', 'TEXT'], [lixpy_wellid_field, new_lixpy_wellid_field_type], ['mn_et_id', 'TEXT']]

arcpy.management.AddFields(xsln_pts, output_fields)
  
#%% 10 Create points at lixpy/stratline intersections

printit("Creating points at lixpy stratline intersections.")
lixpy_stratline_intersect = os.path.join(scratch_gdb, 'lixpy_stratline_intersect')
arcpy.analysis.Intersect([lixpy_all_orig, strat_all_orig], lixpy_stratline_intersect, 'NO_FID', '', 'POINT')

#%% 11 Add source attribute to lixpy intersect points

printit("Adding source attribute to lixpy stratline intersection points.")

arcpy.management.AddField(lixpy_stratline_intersect, 'source', 'TEXT')
arcpy.management.CalculateField(lixpy_stratline_intersect, 'source', "'well intersects stratline'")

#%% 12 Convert lixpy points to real xyz and populate z feet field

#xy coordinates are xy coordinates of the well, or xy coordinates in lixpy attribute
#z coordinate is the y value of the point created with the intersect tool,
#corrected for VE and meters/feet conversion
printit("Converting lixpy intersection points to mapview and adding to output file.")

#Count number of points in lixpy stratline intersections
# to keep track of progress
result = arcpy.management.GetCount(lixpy_stratline_intersect)
lix_strat_count = result[0]

#loop through lixpy stratline intersection points
i = 0
with arcpy.da.SearchCursor(lixpy_stratline_intersect, ['SHAPE@Y', 'x_coord', 'y_coord', lixpy_wellid_field, stratline_etid_field, 
                                           stratline_unit_field, 'source', 'mn_et_id']) as lix_cursor:
    for point in lix_cursor:
        i +=1 # to track progress
        if i % 1000 == 0:
            printit("Working on point number {0} out of {1}.".format(i, lix_strat_count))
        mn_et_id_num = float(point[7])
        x = point[1] #x coordinate of well in x_coord attribute
        y = point[2] #y coordinate of well in y_coord attribute
        z_2d = point[0] #y coordinate in point geometry
        
        #calculate true z coordinate by reversing the equation below
        #y_2d = ((vertex.Z * 0.3048) - (county_relief * mn_etid_int)) * vertical_exaggeration
        z = ((z_2d - 23100000) /(vertical_exaggeration * 0.3048) + ((county_relief * mn_et_id_num) / 0.3048))
        #define other attribute variables
        wellid = point[3]
        etid = point[4]
        unit = point[5]
        source = point[6]
        point_geometry = arcpy.Point(x, y) #new point geometry is same as well

        #create geometry in output file, storing z elevation in attribute
        with arcpy.da.InsertCursor(xsln_pts, ['SHAPE@', stratline_etid_field, stratline_unit_field,
                                              'z_feet', 'source', lixpy_wellid_field, 'mn_et_id']) as pts_cursor:
            pts_cursor.insertRow([point_geometry, etid, unit, z, source, wellid, mn_et_id_num])

#%% 13 convert vertices to points

strat_pts = os.path.join(scratch_gdb, 'stratline_points_all')
#convert stratline vertices to points
arcpy.management.FeatureVerticesToPoints(strat_all_orig, strat_pts)

#%% 14 Add source attribute to stratline points file

printit("Adding source attribute to stratline vertex points.")
arcpy.management.AddField(strat_pts, 'source', 'TEXT')
arcpy.management.CalculateField(strat_pts, 'source', "'stratline vertex'")

#%% 15 Convert stratline points to real xyz

printit("Converting stratline vertex points to mapview and adding to output file.")

#loop through cross sections
with arcpy.da.SearchCursor(xsln_file_orig, ['SHAPE@', xsln_etid_field, 'mn_et_id']) as xsln_cursor:
    for line in xsln_cursor:
        etid = line[1]
        mn_et_id = line[2]
        mn_et_id_num = float(mn_et_id)
        printit("Working on xsln {0} points.".format(etid))
        pointlist = []
        for vertex in line[0].getPart(0):
            # List vertices in xsln
            xsln_y = vertex.Y
            pointlist.append(xsln_y)
        if len(pointlist) > 2:
            printit("Warning: xsln {0} has more than 2 vertices. It may not be straight East/West, and points will not convert correctly".format(etid))
        #throw an error if xsln is not straight east/west
        first_y = pointlist[0]
        last_y = pointlist[-1]
        if first_y != last_y:
            printerror("!!ERROR!!: xsln {0} vertices do not have the same y coordinate. Points will not plot correctly.".format(etid))
        where_clause = "{0}='{1}'".format(stratline_etid_field, etid)
        #search through strat vertex points along current xsln
        with arcpy.da.SearchCursor(strat_pts, ['SHAPE@X', 'SHAPE@Y', stratline_unit_field, 'source'], 
                                   where_clause) as strat_cursor:
            for point in strat_cursor:
                x_2d = point[0] #2d geometry
                y_2d = point[1] #2d geometry
                unit = point[2]
                source = point[3]
                #x coordinate stays the same
                x = x_2d
                #y coordinate equals y coordinate of xsln
                y = first_y 
                #calculate true z coordinate by reversing the equation below
                #y_2d = ((vertex.Z * 0.3048) - (county_relief * mn_etid_int)) * vertical_exaggeration
                z = ((y_2d - 23100000) /(vertical_exaggeration * 0.3048) + ((county_relief * mn_et_id_num) / 0.3048))
  
                point_geometry = arcpy.Point(x,y)
                #create geometry in output file, storing z elevation in attribute
                with arcpy.da.InsertCursor(xsln_pts, ['SHAPE@', stratline_etid_field, stratline_unit_field,
                                                      'z_feet', 'source', 'mn_et_id']) as pts_cursor:
                    pts_cursor.insertRow([point_geometry, etid, unit, z, source, mn_et_id])

#%% 16 Delete temporary files

if delete_temp_gdb:
    try: arcpy.management.Delete(scratch_gdb)
    except: printit("Unable to delete scratch gdb.")
         
#%% 17 Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))