#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Create Rasters from TINs
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: November 2022
'''
This script converts sand model TIN surfaces into raster surfaces and creates
unit thicknes and depth raster surfaces. Output rasters are corrected to ensure
they are entirely below overlying units and above bedrock. They are snapped to 
a reference DEM. The user can select output raster cell size.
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
        
def FieldExists(dataset, field_name):
    if field_name in [field.name for field in arcpy.ListFields(dataset)]:
        return True
    else:
        printerror("!!ERROR!!: {0} field does not exist in {1}."
                .format(field_name, os.path.basename(dataset)))

# %% Set parameters to work in testing and compiled geopocessing tool

if (len(sys.argv) > 1):
    final_output_folder = arcpy.GetParameterAsText(0) #folder with TIN surfaces
    final_output_gdb = arcpy.GetParameterAsText(1) #gdb for saving final rasters
    scratch_folder = arcpy.GetParameterAsText(2)
    surface_topo_raster = arcpy.GetParameterAsText(3) 
    bedrock_topo_raster = arcpy.GetParameterAsText(4)
    unitlist_table = arcpy.GetParameterAsText(5)
    #masks_fc = arcpy.GetParameterAsText(6)
    #mask_unit_field = arcpy.GetParameterAsText(7)
    raster_cell_size = int(arcpy.GetParameterAsText(6))
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    final_output_folder = r'D:\TIN_SandModel_Programming\Testing111522\final_TINs' #folder with TIN surfaces
    final_output_gdb = r'D:\TIN_SandModel_Programming\Testing111522\finalgrids.gdb' #gdb for saving final rasters
    scratch_folder = r'D:\TIN_SandModel_Programming\Testing111522\scratch'
    surface_topo_raster = r'D:\TIN_SandModel_Programming\Testing111522\SandModeling_TIN.gdb\topo_grid_surface' #raster to snap to
    bedrock_topo_raster = r'D:\TIN_SandModel_Programming\Testing111522\SandModeling_TIN.gdb\topo_grid_bedrock'
    unitlist_table = r'D:\TIN_SandModel_Programming\Testing111522\SandModeling_TIN.gdb\unitlist'
    #masks_fc = r'D:\TIN_SandModel_Programming\Testing111522\unit_masks.gdb\smooth_masks_final'
    #mask_unit_field = 'unit'
    raster_cell_size = 30
    printit("Variables set with hard-coded parameters for testing.")

#%% Create scratch gdb in scratch folder

arcpy.env.overwriteOutput = True
arcpy.management.CreateFileGDB(scratch_folder, 'scratch_cr.gdb')
scratch_output_gdb = os.path.join(scratch_folder, 'scratch_cr.gdb')

#%% Make list of units from top to bottom

#check that unitlist table has correct field
FieldExists(unitlist_table, 'MapUnit')
unitlist = []
with arcpy.da.SearchCursor(unitlist_table, ['MapUnit']) as cursor:
    for row in cursor:
        unit = row[0]
        unitlist.append(unit)

printit("Unitlist is {0}".format(unitlist))
#%% Convert TIN bases to raster and save in temporary scratch gdb

arcpy.env.workspace = final_output_folder
printit("Converting TIN bases to rasters.")
base_list = arcpy.ListFiles("*_base")
for tin in base_list:
    printit("Working on {0}.".format(os.path.basename(tin)))
    tin_path = os.path.join(final_output_folder, tin)
    raster = os.path.join(scratch_output_gdb, tin)
    #snap to surface raster and convert to raster save base in scratch gdb
    arcpy.env.snapRaster = surface_topo_raster
    arcpy.ddd.TinRaster(tin_path, raster, 'FLOAT', '', 'CELLSIZE', 1, raster_cell_size)

#%% Set working surface to equal surface topo. Define bedrock raster and set raster snapping environment

working_surf = arcpy.sa.Raster(surface_topo_raster)
bedrock_raster = arcpy.sa.Raster(bedrock_topo_raster)

arcpy.env.snapRaster = surface_topo_raster

#%% Clip working surface to each unit and create new working surface and base for each unit

for unit in unitlist:
    printit("Working on unit {0}".format(unit))
    #define unit base raster that's saved in scratch gdb
    base = arcpy.sa.Raster(os.path.join(scratch_output_gdb, unit + "_base"))
    
    #create feature layer of unit mask
    #printit("Clipping working surface to create top raster for unit {0}.".format(unit))
    #mask_where_clause = "{0}='{1}'".format(mask_unit_field, unit)
    #unit_mask = unit + "_mask"
    #arcpy.management.MakeFeatureLayer(masks_fc, unit_mask, mask_where_clause)

    #clip working surface using unit base and save as unit top in final output gdb
    out_top_result = arcpy.sa.ExtractByMask(working_surf, base, 'INSIDE')
    out_top = os.path.join(final_output_gdb, unit + "_top")
    out_top_result.save(out_top)

    #clip working surface using unit mask and save as unit top in final output gdb
    #out_top_temp = os.path.join(scratch_output_gdb, unit + "_top_temp")
    #arcpy.env.snapRaster = surface_topo_raster
    #snap raster doesn't seem to work here, and neither does the "no maintain extent" parameter. ugh.
    #arcpy.management.Clip(working_surf, '', out_top_temp, unit_mask, '', 'ClippingGeometry', 'NO_MAINTAIN_EXTENT')
    #because snap raster doesn't work, have to resample the raster to keep the cells aligned.
    #out_top = os.path.join(final_output_gdb, unit + "_top")
    #arcpy.env.snapRaster = surface_topo_raster
    #arcpy.management.Resample(out_top_temp, out_top, raster_cell_size)
 
    #if base > working_surf, make it working_surf - 3ft. Else, keep it the same.
    printit("Creating corrected base raster for unit {0}".format(unit))
    base_obj = arcpy.sa.Con(base > working_surf, working_surf - 3, base)
    
    #correct for bedrock
    #if base < bedrock, make it equal to bedrock. Else, keep it the same.
    base_obj2 = arcpy.sa.Con(base_obj < bedrock_raster, bedrock_raster, base_obj)
    
    #save output base in final output gdb
    out_base = os.path.join(final_output_gdb, unit + "_base")
    base_obj2.save(out_base)
    
    #mosaic base surface with working surface and save in scratch gdb
    printit("Creating new working surface for unit {0}".format(unit))
    arcpy.env.snapRaster = surface_topo_raster
    arcpy.management.MosaicToNewRaster((working_surf, out_base), scratch_output_gdb, unit + "_surf", '', '32_BIT_FLOAT', '', 1, 'LAST', 'LAST')
    
    #set working surface variable to equal new working surface raster
    working_surf = arcpy.sa.Raster(os.path.join(scratch_output_gdb, unit + "_surf"))
        
#%% Create unit thickness and depth rasters 
surf_topo = arcpy.sa.Raster(surface_topo_raster)

printit("Creating unit thickness and depth rasters. Time is {0}.".format(datetime.datetime.now().strftime("%X")))
for unit in unitlist:
    printit("Working on {0}.".format(unit))
    
    #get file path for base raster and check that it exists
    base_path = os.path.join(final_output_gdb, unit + "_base")
    FileExists(base_path)
    #convert to raster object
    base = arcpy.sa.Raster(base_path)
    
    #get file path for top raster and check that it exists
    top_path = os.path.join(final_output_gdb, unit + "_top")
    FileExists(top_path)
    #convert to raster object
    top = arcpy.sa.Raster(top_path)
    FileExists(top)
    
    #set snap environment, subtract, and save thickness raster
    arcpy.env.snapRaster = surface_topo_raster
    thick = top - base
    thick.save(os.path.join(final_output_gdb, unit + "_thck"))
    
    #create depth raster
    depth = surf_topo - top
    depth.save(os.path.join(final_output_gdb, unit + "_depth"))

# %% Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))