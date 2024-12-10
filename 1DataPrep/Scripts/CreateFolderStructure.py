##!/usr/bin/env python3
## -*- coding: utf-8 -*-

# Create Sand Modeling Folder Structure
# Created by Sarah Francis, Minnesota Geological Survey
# Created Date: July 2022, Updated November 2022
'''
This script sets up the folder structure for the TIN sand model. It imports 
necessary files and creates folders and geodatabases. It checks to make sure
cross-section view files are in the stacked system, and that "et_id" and 
"mn_et_id" fields exist where they are needed.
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

def FieldExists(dataset, field_name):
    if field_name in [field.name for field in arcpy.ListFields(dataset)]:
        return True
    else:
        printerror("!!ERROR!!: {0} field does not exist in {1}. Add field or sand model tools will fail."
                .format(field_name, os.path.basename(dataset)))

#%% 2 Set parameters to work in testing and compiled geopocessing tool

if (len(sys.argv) > 1):
    #parameters retrieved by compiled geoprocessing tool
    folder = arcpy.GetParameterAsText(0)
    stratlines = arcpy.GetParameterAsText(1) #in stacked
    densify_dist = int(arcpy.GetParameterAsText(2))
    county_boundary = arcpy.GetParameterAsText(3)
    lixpys = arcpy.GetParameterAsText(4) #lines
    bedtopo_profiles = arcpy.GetParameterAsText(5) #in stacked
    surftopo_profiles = arcpy.GetParameterAsText(6) #in stacked
    sgpg = arcpy.GetParameterAsText(7)
    xsln = arcpy.GetParameterAsText(8)
    bedtopo_grid = arcpy.GetParameterAsText(9)
    surftopo_grid = arcpy.GetParameterAsText(10)
    unitlist_txt = arcpy.GetParameterAsText(11) #text file
    surface_unitlist_txt = arcpy.GetParameterAsText(12) 
    printit("Variables set with tool parameter inputs.")

else:
    # hard-coded parameters used for testing
    folder = r'D:\TIN_SandModel_Programming\Testing111522' #folder where output gdb should be saved
    stratlines = r'D:\DakotaSandModel\TINmodel_110122\SandModeling_TIN.gdb\all_strat_stacked' # stratliens drawn by the geologist in stacked display
    densify_dist = 100 #densify distance for stratlines, in meters
    county_boundary = r'D:\DakotaSandModel\TINmodel_110122\SandModeling_TIN.gdb\county_boundary' #county boundary polygon
    lixpys = r'D:\DakotaSandModel\TINmodel_110122\SandModeling_TIN.gdb\lixpys_stacked' #lixpy lines in stacked display
    bedtopo_profiles = r'D:\DakotaSandModel\TINmodel_110122\SandModeling_TIN.gdb\profiles_bedtopo_stacked' #bedrock topography profiles in stacked display
    surftopo_profiles = r'D:\DakotaSandModel\TINmodel_110122\SandModeling_TIN.gdb\profiles_surftopo_stacked' #surface topography profiles in stacked display
    sgpg = r'D:\DakotaSandModel\TINmodel_110122\unit_masks.gdb\sgpg' #polygon feature class with surface unit information
    xsln = r'D:\DakotaSandModel\TINmodel_110122\SandModeling_TIN.gdb\xsln' #mapview cross section line file
    bedtopo_grid = r'D:\DakotaSandModel\TINmodel_110122\SandModeling_TIN.gdb\topo_grid_bedrock' #bedrock topography raster
    surftopo_grid = r'D:\DakotaSandModel\TINmodel_110122\SandModeling_TIN.gdb\topo_grid_surface' #surface topography raster
    unitlist_txt = r'D:\DakotaSandModel\TINmodel_103122\unitlist.txt' #text file with units in stratigraphic order
    surface_unitlist_txt = r'D:\DakotaSandModel\TINmodel_103122\surface_unitlist.txt' #text file with surface units in stratigraphic order
    
    printit("Variables set with hard-coded parameters for testing.")

#%% 3 Data QC: check that stratlines, lixpys, bedtopo, and surftopo are in stacked
stacked_fail = False
stacked_fail_count = 0

#check stratlines
try:
    desc = arcpy.Describe(stratlines)
    xmin = desc.extent.XMin
    xmax = desc.extent.XMax
    ymin = desc.extent.YMin
    ymax = desc.extent.YMax
    yrange = ymax - ymin
    #check to see if it's in true Y by checking minimum x
    if xmin < 150000:
        printerror("ERROR!! {0} is not in stacked system. Please convert and retry.".format(stratlines))
        stacked_fail = True
        stacked_fail_count += 1
    #check to see if it's in true X by checking range of Y extent
    if yrange < 20000:
        printerror("ERROR!! {0} is not in stacked system. Please convert and retry.".format(stratlines))
        stacked_fail = True
        stacked_fail_count += 1
except:
    printit("No stratlines.")
    
#check bedtopo profiles
try:
    desc = arcpy.Describe(bedtopo_profiles)
    xmin = desc.extent.XMin
    xmax = desc.extent.XMax
    ymin = desc.extent.YMin
    ymax = desc.extent.YMax
    yrange = ymax - ymin
    #check to see if it's in true Y by checking minimum x
    if xmin < 150000:
        printerror("ERROR!! {0} is not in stacked system. Please convert and retry.".format(bedtopo_profiles))
        stacked_fail = True
        stacked_fail_count += 1
    #check to see if it's in true X by checking range of Y extent
    if yrange < 20000:
        printerror("ERROR!! {0} is not in stacked system. Please convert and retry.".format(bedtopo_profiles))
        stacked_fail = True
        stacked_fail_count += 1
except:
    printit("No bedrock profiles.")

#check surftopo profiles
try:
    desc = arcpy.Describe(surftopo_profiles)
    xmin = desc.extent.XMin
    xmax = desc.extent.XMax
    ymin = desc.extent.YMin
    ymax = desc.extent.YMax
    yrange = ymax - ymin
    #check to see if it's in true Y by checking minimum x
    if xmin < 150000:
        printerror("ERROR!! {0} is not in stacked system. Please convert and retry.".format(surftopo_profiles))
        stacked_fail = True
        stacked_fail_count += 1
    #check to see if it's in true X by checking range of Y extent
    if yrange < 20000:
        printerror("ERROR!! {0} is not in stacked system. Please convert and retry.".format(surftopo_profiles))
        stacked_fail = True
        stacked_fail_count += 1
except:
    printit("No surface topo profiles.")

#check lixpys
try:
    desc = arcpy.Describe(lixpys)
    xmin = desc.extent.XMin
    xmax = desc.extent.XMax
    ymin = desc.extent.YMin
    ymax = desc.extent.YMax
    yrange = ymax - ymin
    #check to see if it's in true Y by checking minimum x
    if xmin < 150000:
        printerror("ERROR!! {0} is not in stacked system. Please convert and retry.".format(lixpys))
        stacked_fail = True
        stacked_fail_count += 1
    #check to see if it's in true X by checking range of Y extent
    if yrange < 20000:
        printerror("ERROR!! {0} is not in stacked system. Please convert and retry.".format(lixpys))
        stacked_fail = True
        stacked_fail_count += 1
except:
    printit("No lixpys.")

if stacked_fail == False:
    printit("Good, cross section files are in stacked system.")
elif stacked_fail_count > 0:
    printerror("!!ERROR!! One or more file(s) is NOT in stacked system. STOP and convert before proceeding.")

#%% 4 Check for xs ID fields and set overwrite environment

arcpy.env.overwriteOutput = True

try: 
    FieldExists(bedtopo_profiles, 'et_id')
    FieldExists(bedtopo_profiles, 'mn_et_id')
except: printit("Could not check for et_id and mn_et_id fields in bedtopo profiles because no parameter was defined.")

try: 
    FieldExists(surftopo_profiles, 'et_id')
    FieldExists(surftopo_profiles, 'mn_et_id')
except: printit("Could not check for et_id and mn_et_id fields in surftopo profiles because no parameter was defined.")

try: 
    FieldExists(lixpys, 'et_id')
    FieldExists(lixpys, 'mn_et_id')
except: printit("Could not check for et_id and mn_et_id fields in lixpys because no parameter was defined.")

try: 
    FieldExists(stratlines, 'et_id')
    FieldExists(stratlines, 'mn_et_id')
    FieldExists(stratlines, 'MapUnit')
except: printit("Could not check for et_id, mn_et_id, and MapUnit fields in stratlines because no parameter was defined.")

try: 
    FieldExists(xsln, 'et_id')
    FieldExists(xsln, 'mn_et_id')
except: printit("Could not check for et_id and mn_et_id fields in xsln because no parameter was defined.")

#%% 5 Create gdb "SandModeling_TIN"

arcpy.management.CreateFileGDB(folder,'SandModeling_TIN.gdb')
sandmodel_gdb = os.path.join(folder, "SandModeling_TIN.gdb")

#%% 6 Add Files

printit("Adding input data to sand modeling gdb.")
#densify and add stratlines
printit("Densifying stratlines and dissolving by unit, et_id, and mn_et_id.")
#dissolve stratlines by unit (to not densify original)
try:
    strat_all = os.path.join(sandmodel_gdb, 'all_strat')
    arcpy.management.Dissolve(stratlines, strat_all, ['MapUnit', 'et_id', 'mn_et_id'], '', 'SINGLE_PART')
    arcpy.edit.Densify(strat_all, 'DISTANCE', densify_dist)
except: printit("No stratlines added to gdb.")
#add county boundary
try: arcpy.conversion.FeatureClassToFeatureClass(county_boundary, sandmodel_gdb, "county_boundary")
except: printit("No county boundary added to gdb.")
#add lixpys
try: arcpy.conversion.FeatureClassToFeatureClass(lixpys, sandmodel_gdb, "lixpys")
except: printit("No lixpys added to gdb.")
#add bedtopo profiles
try: arcpy.conversion.FeatureClassToFeatureClass(bedtopo_profiles, sandmodel_gdb, "profiles_bedtopo")
except: printit("No bedtopo profiles added to gdb.")
#add surftopo profiles
try: arcpy.conversion.FeatureClassToFeatureClass(surftopo_profiles, sandmodel_gdb, "profiles_surftopo")
except: printit("No surftopo profiles added to gdb.")
#add xsln
try: arcpy.conversion.FeatureClassToFeatureClass(xsln, sandmodel_gdb, "xsln")
except: printit("No xsln file added to gdb.")
#add bedtopo grid
try:
    arcpy.env.snapRaster = surftopo_grid
    arcpy.management.CopyRaster(bedtopo_grid, os.path.join(sandmodel_gdb, 'topo_grid_bedrock'))
except: printit("No bedtopo raster added to gdb.")
#add surftopo grid
try:
    arcpy.env.snapRaster = surftopo_grid
    arcpy.management.CopyRaster(surftopo_grid, os.path.join(sandmodel_gdb, 'topo_grid_surface'))
except: printit("No surftopo raster added to gdb.")

#%% 7 convert unit list text file to gdb table
try:
    printit("Converting unit list text file to gdb table.")
    txt_file = open(unitlist_txt).readlines()
    #create empty list for appending unit names
    unitlist = []
    #remove "\n" line break from each unit name and add to empty list
    for units in txt_file:
        replace = units.replace("\n", "")
        unitlist.append(replace)
    #remove extra spaces and tabs from list items
    i = 0
    while i < len(unitlist):
        unitlist[i] = unitlist[i].strip()
        i += 1
    #remove blank list items
    while '' in unitlist:
        unitlist.remove('')
    
    #check for duplicates in unit list
    def duplicatecheck(list):
        if len(set(list)) == len(list):
            printit("There are no duplicates in text file.") 
        else:
            printerror("!!ERROR!! Unit list has duplicates. Please edit to remove and then retry.") #add error
            
    duplicatecheck(unitlist)
    
    #Create new gdb table and add unit field
    arcpy.management.CreateTable(sandmodel_gdb, 'unitlist')
    unitlist_table = os.path.join(sandmodel_gdb, 'unitlist')
    arcpy.management.AddField(unitlist_table, 'MapUnit', 'TEXT', '', '', 10)
    
    #Add a row for each unit and populate the unit field
    with arcpy.da.InsertCursor(unitlist_table, ['MapUnit']) as cursor:
        for unit in unitlist:
            cursor.insertRow([unit])

except: printit("No unitlist added to gdb")

#%% 8 convert surface unit list text file to gdb table
try:
    printit("Converting surface unit list text file to gdb table.")
    txt_file = open(surface_unitlist_txt).readlines()
    #create empty list for appending unit names
    unitlist = []
    #remove "\n" line break from each unit name and add to empty list
    for units in txt_file:
        replace = units.replace("\n", "")
        unitlist.append(replace)
    #remove extra spaces and tabs from list items
    i = 0
    while i < len(unitlist):
        unitlist[i] = unitlist[i].strip()
        i += 1
    #remove blank list items
    while '' in unitlist:
        unitlist.remove('')
    
    #check for duplicates in unit list
    def duplicatecheck(list):
        if len(set(list)) == len(list):
            printit("There are no duplicates in text file.") 
        else:
            printerror("!!ERROR!! Unit list has duplicates. Please edit to remove and then retry.") #add error
            
    duplicatecheck(unitlist)
    
    #Create new gdb table and add unit field
    arcpy.management.CreateTable(sandmodel_gdb, 'unitlist_surficial')
    unitlist_table = os.path.join(sandmodel_gdb, 'unitlist_surficial')
    arcpy.management.AddField(unitlist_table, 'MapUnit', 'TEXT', '', '', 10)
    
    #Add a row for each unit and populate the unit field
    with arcpy.da.InsertCursor(unitlist_table, ['MapUnit']) as cursor:
        for unit in unitlist:
            cursor.insertRow([unit])
except: printit("No surface unitlist added to gdb.")

#%% 9 Create additional folders and geodatabases

printit("Creating additional folders and geodatabases.")
#Create gdb "finalgrids"
arcpy.management.CreateFileGDB(folder,'finalgrids.gdb')
#Create gdb "finalgrids_clipped"
arcpy.management.CreateFileGDB(folder,'finalgrids_clipped.gdb')
#Create gdb for profiles from output surfaces
arcpy.management.CreateFileGDB(folder,'unit_surface_profiles.gdb')
#create folder for final TINs
arcpy.management.CreateFolder(folder, 'final_TINs')
#Create gdb "unit_masks"
masks_gdb = os.path.join(folder, 'unit_masks.gdb')
arcpy.management.CreateFileGDB(folder,'unit_masks.gdb')
#add sgpg
try: 
    arcpy.conversion.FeatureClassToFeatureClass(sgpg, masks_gdb, "sgpg")
    FieldExists(sgpg, 'MapUnit')
except: printit("No surficial geology polygons added.")
#Create folder "scratch"
arcpy.management.CreateFolder(folder, 'scratch')

#%% 10 dissolve stratlines by attribute and create multipart features for map series reference

#printit("Creating unit reference file for map series in Pro.")
#mapseries_ref = os.path.join(sandmodel_gdb, 'unit_mapseries_ref')
#arcpy.management.Dissolve(strat_all, mapseries_ref, 'unit')

#%% 11 Record and print tool end time
toolend = datetime.datetime.now()
toolelapsed = toolend - toolstart
printit('Tool completed at {0}. Elapsed time: {1}. Youre a wizard!'.format(toolend, toolelapsed))