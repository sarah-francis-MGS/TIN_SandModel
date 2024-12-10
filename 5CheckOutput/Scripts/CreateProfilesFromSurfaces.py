#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Create Profiles from Surfaces
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: November 2022
'''
This script creates stratline profiles from unit bottom raster and TIN
surfaces. Script will create a geodatabase in user-defined location. Outputs 
are attributed with cross section et_id and unit grid source. Outputs are: 
3-dimensional stratlines that can be viewed in a local scene, and
2-dimensional stratlines that can be viewed in stacked view for 
both TIN and raster surfaces.
'''

# %% Import modules and define functions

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

# %% Set parameters to work in testing and compiled geopocessing tool

if (len(sys.argv) > 1):
    raster_profiles = arcpy.GetParameter(0) #boolean value, set true if user wants to make profiles from rasters
    tin_profiles = arcpy.GetParameter(1) #boolean value, set true if user wants to make profiles from TINs
    finalgrids_gdb = arcpy.GetParameterAsText(2) #input gdb with rasters, appears if raster_profiles == True
    finalTINs_folder = arcpy.GetParameterAsText(3) #input folder with TINs, appears if tin_profiles == True
    xsln_file_orig = arcpy.GetParameterAsText(4) #mapview xsln file
    xsln_etid_field = arcpy.GetParameterAsText(5) #mapview cross section id field
    output_gdb = arcpy.GetParameterAsText(6) #gdb where output should be saved
    dist = int(arcpy.GetParameterAsText(7)) #sample distance for TIN surfaces
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    raster_profiles = True
    tin_profiles = True
    finalgrids_gdb = r'D:\TIN_SandModel_Programming\Testing111522\finalgrids.gdb' #input gdb
    finalTINs_folder = r'D:\TIN_SandModel_Programming\Testing111522\final_TINs'
    xsln_file_orig = r'D:\DakotaSandModel\TINmodel_103122\SandModeling_TIN.gdb\xsln'
    xsln_etid_field = 'et_id'
    output_gdb = r'D:\TIN_SandModel_Programming\Testing111522\profiles_test_111822.gdb' #already existing gdb for storing output
    dist = 5 #sample distance for TIN surfaces
    printit("Variables set with hard-coded parameters for testing.")

#set stacked display constants
vertical_exaggeration = 50
county_relief = 700
arcpy.env.overwriteOutput = True
delete_temp_files = True

#%% Check that xsln file has mn_et_id

if 'mn_et_id' not in [field.name for field in arcpy.ListFields(xsln_file_orig)]:
    printerror("!!ERROR!! xsln file does not have mn_et_id field, which is needed to plot in stacked display.")
    printerror("Cancel tool and join mn_et_id field and try again.")
else:
    printit("Good, xsln file has mn_et_id field.")

# %% Set spatial reference based on xsln file

spatialref = arcpy.Describe(xsln_file_orig).spatialReference
if spatialref.name == "Unknown":
    printerror("!!ERROR!!: {0} file has an unknown spatial reference. Continuing may result in errors.".format(os.path.basename(xsln_file_orig)))
else:
    printit("Spatial reference set as {0} to match {1} file.".format(spatialref.name, os.path.basename(xsln_file_orig)))

# %% Create 3D stratlines from final TIN unit bases
if tin_profiles == True:
    # Create feature dataset for storing output 3d lines
    printit("Creating feature dataset for temporary storage of 3d stratlines.")
    stratline_3d_byunit = os.path.join(output_gdb, 'stratline_3d_byunit_TIN')
    arcpy.management.CreateFeatureDataset(output_gdb, 'stratline_3d_byunit_TIN', spatialref)
    
    printit("Listing unit basees.")
    # Create lists of unit base TINs
    arcpy.env.workspace = finalTINs_folder
    
    unit_grids = arcpy.ListFiles('*_base')
    
    if len(unit_grids) == 0:
        printerror("!!ERROR!!: {0} does not contain any TINs  with _base in the filename. Tool will not run correctly.".format(finalTINs_folder))
        
    printit("Creating 3d stratlines from unit base TINs")
    # Use interpolate shape tool to make 3d stratline file for each unit
    for grid in unit_grids:
        printit("Working on {0}".format(grid))
        grid_output_filepath = os.path.join(stratline_3d_byunit, grid)
        arcpy.ddd.InterpolateShape(grid, xsln_file_orig, grid_output_filepath, dist, '', 'LINEAR')
    
    #Merge 3d stratlines into one file
    
    printit("Listing 3d stratlines in feature dataset.")
    arcpy.env.workspace = stratline_3d_byunit
    stratlines_3d_list_names = arcpy.ListFeatureClasses()
    stratlines_3d_list = []
    for name in stratlines_3d_list_names:
        path = os.path.join(stratline_3d_byunit, name)
        stratlines_3d_list.append(path)
        
    # Add unit grid attribute by getting it from the filename
    printit("Adding unit name to stratline feature classes.")
    for fc in stratlines_3d_list:
        arcpy.management.AddField(fc, 'MapUnit', 'TEXT')
        grid_name = os.path.basename(fc)
        unit = grid_name.replace("_base", "")
        expression = '"{0}"'.format(unit)
        arcpy.management.CalculateField(fc, 'MapUnit', expression)
    
    printit("Merging 3d stratlines into one file.")
    stratlines_3d_multipart = os.path.join(output_gdb, 'stratlines_3d_multipart_TIN')
    arcpy.management.Merge(stratlines_3d_list, stratlines_3d_multipart)
    
    printit("Converting multipart 3d stratlines into single part.")
    # Multipart to singlepart
    stratlines_3d = os.path.join(output_gdb, 'TIN_profiles_3d')
    arcpy.management.MultipartToSinglepart(stratlines_3d_multipart, stratlines_3d)
    
    printit("Creating feature dataset for storing 3d stratlines by cross section number.")
    # Create feature dataset for storing 3d stratlines by cross section
    stratline_3d_byxsec = os.path.join(output_gdb, 'stratline_3d_byxsec_TIN')
    arcpy.management.CreateFeatureDataset(output_gdb, 'stratline_3d_byxsec_TIN', spatialref)
    
    # Delete multipart stratlines
    printit("Deleting multipart stratlines file.")
    arcpy.management.Delete(stratlines_3d_multipart)
    
    # Convert 3D xsln's to 2D view
    
    # Create empty 2d stratline file
    
    printit("Creating empty 2d stratline file for geometry creation.")
    stratlines_2d = os.path.join(output_gdb, 'TIN_profiles_2d')
    arcpy.management.CreateFeatureclass(output_gdb, 'TIN_profiles_2d', 'POLYLINE', '', 'DISABLED', 'DISABLED')
    # Add fields to empty 2d stratline file
    fields_2d = [[xsln_etid_field, 'TEXT'], ['mn_et_id', 'TEXT'], ['MapUnit', 'TEXT', '', 10]]
    arcpy.management.AddFields(stratlines_2d, fields_2d)
    
    # Convert to 2d view and write geometry
    printit("Starting 2D geometry creation.")
    with arcpy.da.SearchCursor(xsln_file_orig, ['OID@', 'SHAPE@', xsln_etid_field, 'mn_et_id']) as xsln:
        for line in xsln:
            et_id = line[2]
            mn_et_id = line[3]
            mn_etid_float = float(mn_et_id)
            stratline_by_xs_file = os.path.join(stratline_3d_byxsec, "{0}_{1}".format(xsln_etid_field, et_id))
            arcpy.analysis.Select(stratlines_3d, stratline_by_xs_file, '"{0}" = \'{1}\''.format(xsln_etid_field, et_id))
            printit("Writing 2D geometry xsec number {0}".format(et_id))
            with arcpy.da.SearchCursor(stratline_by_xs_file, ['SHAPE@','MapUnit']) as stratline:
                for feature in stratline:
                    unit = feature[1]
                    stratline_pointlist = []
                    # Convert vertices into 2d space and put them in an array
                    for vertex in feature[0].getPart(0):
                        x_2d = vertex.X
                        #y_2d = vertex.Z * vertical_exaggeration * 0.3048
                        y_2d = (((vertex.Z * 0.3048) - (county_relief * mn_etid_float)) * vertical_exaggeration) + 23100000
                        xy_xsecview = arcpy.Point(x_2d, y_2d)
                        stratline_pointlist.append(xy_xsecview)
                    stratline_array = arcpy.Array(stratline_pointlist)
                    stratline_polyline = arcpy.Polyline(stratline_array)
                    # Use Update cursor to write geometry to new file
                    with arcpy.da.InsertCursor(stratlines_2d, ['SHAPE@', xsln_etid_field,'MapUnit', 'mn_et_id']) as cursor2d:
                        cursor2d.insertRow([stratline_polyline, et_id, unit, mn_et_id])
                    
    # Delete temporary feature datasets
    if delete_temp_files == True:
        printit("Deleting temporary feature datasets.")
        try:
            arcpy.management.Delete(stratline_3d_byxsec)
        except:
            printit("Unable to delete temp feature dataset {0}.".format(stratline_3d_byxsec))
        try:
            arcpy.management.Delete(stratline_3d_byunit)
        except:
            printit("Unable to delete temp feature dataset {0}.".format(stratline_3d_byunit))

#%% Create stratlines from grids
if raster_profiles == True:
    # Create feature dataset for storing output 3d lines
    arcpy.env.overwriteOutput = True
    printit("Creating feature dataset for temporary storage of 3d stratlines.")
    stratline_3d_byunit = os.path.join(output_gdb, 'stratline_3d_byunit_raster')
    arcpy.management.CreateFeatureDataset(output_gdb, 'stratline_3d_byunit_raster', spatialref)
    
    printit("Listing unit basees.")
    # Create lists of unit top and base rasters
    arcpy.env.workspace = finalgrids_gdb
    
    unit_grids = arcpy.ListRasters('*_base')
    
    if len(unit_grids) == 0:
        printerror("!!ERROR!!: {0} does not contain any rasters with _base in the filename. Tool will not run correctly.".format(finalgrids_gdb))
        
    printit("Creating 3d stratlines from unit base rasters")
    # Use interpolate shape tool to make 3d stratline file for each unit
    for grid in unit_grids:
        printit("Working on {0}".format(grid))
        grid_output_filepath = os.path.join(stratline_3d_byunit, grid)
        arcpy.ddd.InterpolateShape(grid, xsln_file_orig, grid_output_filepath)
    
    # Merge 3d stratlines into one file
    
    printit("Listing 3d stratlines in feature dataset.")
    arcpy.env.workspace = stratline_3d_byunit
    stratlines_3d_list_names = arcpy.ListFeatureClasses()
    stratlines_3d_list = []
    for name in stratlines_3d_list_names:
        path = os.path.join(stratline_3d_byunit, name)
        stratlines_3d_list.append(path)
        
    # Add unit grid attribute by getting it from the filename
    printit("Adding unit name to stratline feature classes.")
    for fc in stratlines_3d_list:
        arcpy.management.AddField(fc, 'MapUnit', 'TEXT')
        grid_name = os.path.basename(fc)
        unit = grid_name.replace("_base", "")
        expression = '"{0}"'.format(unit)
        arcpy.management.CalculateField(fc, 'MapUnit', expression)
    
    printit("Merging 3d stratlines into one file.")
    stratlines_3d_multipart = os.path.join(output_gdb, 'stratlines_3d_multipart_raster')
    arcpy.management.Merge(stratlines_3d_list, stratlines_3d_multipart)
    
    printit("Converting multipart 3d stratlines into single part.")
    # Multipart to singlepart
    stratlines_3d = os.path.join(output_gdb, 'raster_profiles_3d')
    arcpy.management.MultipartToSinglepart(stratlines_3d_multipart, stratlines_3d)
    
    printit("Creating feature dataset for storing 3d stratlines by cross section number.")
    # Create feature dataset for storing 3d stratlines by cross section
    stratline_3d_byxsec = os.path.join(output_gdb, 'stratline_3d_byxsec_raster')
    arcpy.management.CreateFeatureDataset(output_gdb, 'stratline_3d_byxsec_raster', spatialref)
    
    # Delete multipart stratlines
    printit("Deleting multipart stratlines file.")
    arcpy.management.Delete(stratlines_3d_multipart)
    
    # Convert 3D xsln's to 2D view
    
    # Create empty 2d stratline file
    printit("Creating empty 2d stratline file for geometry creation.")
    stratlines_2d = os.path.join(output_gdb, 'raster_profiles_2d')
    arcpy.management.CreateFeatureclass(output_gdb, 'raster_profiles_2d', 'POLYLINE', '', 'DISABLED', 'DISABLED')
    # Add fields to empty 2d stratline file
    fields_2d = [[xsln_etid_field, 'TEXT'], ['mn_et_id', 'TEXT'], ['MapUnit', 'TEXT', '', 10]]
    arcpy.management.AddFields(stratlines_2d, fields_2d)
    
    # Convert to 2d view and write geometry
    printit("Starting 2D geometry creation.")
    with arcpy.da.SearchCursor(xsln_file_orig, ['OID@', 'SHAPE@', xsln_etid_field, 'mn_et_id']) as xsln:
        for line in xsln:
            et_id = line[2]
            mn_et_id = line[3]
            mn_etid_float = float(mn_et_id)
            stratline_by_xs_file = os.path.join(stratline_3d_byxsec, "{0}_{1}".format(xsln_etid_field, et_id))
            arcpy.analysis.Select(stratlines_3d, stratline_by_xs_file, '"{0}" = \'{1}\''.format(xsln_etid_field, et_id))
            printit("Writing 2D geometry for xsec number {0}".format(et_id))
            with arcpy.da.SearchCursor(stratline_by_xs_file, ['SHAPE@', 'MapUnit']) as stratline:
                for feature in stratline:
                    unit = feature[1]
                    stratline_pointlist = []
                    # Convert vertices into 2d space and put them in an array
                    for vertex in feature[0].getPart(0):
                        x_2d = vertex.X
                        #y_2d = vertex.Z * vertical_exaggeration * 0.3048
                        y_2d = (((vertex.Z * 0.3048) - (county_relief * mn_etid_float)) * vertical_exaggeration) + 23100000
                        xy_xsecview = arcpy.Point(x_2d, y_2d)
                        stratline_pointlist.append(xy_xsecview)
                    stratline_array = arcpy.Array(stratline_pointlist)
                    stratline_polyline = arcpy.Polyline(stratline_array)
                    # Use Update cursor to write geometry to new file
                    with arcpy.da.InsertCursor(stratlines_2d, ['SHAPE@', xsln_etid_field,'MapUnit', 'mn_et_id']) as cursor2d:
                        cursor2d.insertRow([stratline_polyline, et_id, unit, mn_et_id])
                    
    # Delete temporary feature datasets
    if delete_temp_files == True:
        printit("Deleting temporary feature datasets.")
        try:
            arcpy.management.Delete(stratline_3d_byxsec)
        except:
            printit("Unable to delete temp feature dataset {0}.".format(stratline_3d_byxsec))
        try:
            arcpy.management.Delete(stratline_3d_byunit)
        except:
            printit("Unable to delete temp feature dataset {0}.".format(stratline_3d_byunit))

# %% Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))