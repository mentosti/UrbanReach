import geopandas as gpd
import pandas as pd
import os

import constants as const

# ======================================================================================================================
def calcWardArea(aWardGeojsonFolder):
    ageodfWards = gpd.GeoDataFrame()
    for aDistrict in os.listdir(aWardGeojsonFolder):
        for aWardGeojsonFile in os.listdir('%s/%s' % (aWardGeojsonFolder, aDistrict)):
            ageodf = gpd.read_file('%s/%s/%s' % (aWardGeojsonFolder, aDistrict, aWardGeojsonFile))
            ageodf['wardDistGeoJson'] = '%s - %s' % (aWardGeojsonFile.split('.')[0], aDistrict)
            ageodf = ageodf[['wardDistGeoJson', 'geometry']].loc[ageodf['boundary']=='administrative']
            ageodfWards = gpd.GeoDataFrame(pd.concat([ageodfWards, ageodf]))

    ageodfWards['areaM2'] = ageodfWards['geometry'].to_crs({'init': 'epsg:6933'}).area  # in m2
    ageodfWards.reset_index(inplace=True, drop=True)
    return ageodfWards

# ======================================================================================================================
def calcTravAttribsHexTo2kmPoiCat(adfTravTime, adfHex, adfPOIs):
    # assigns category and type to each POI
    adfTravTime = pd.merge(adfTravTime, adfPOIs[['id2', 'poiType', 'poiCat']], how='left',
                           left_on='poiId', right_on='id2')
    adfTravTime.drop(columns=['id2'], inplace=True)

    dfAvgTimeHex2PoiCatInCols = calc1AttribHexTo2kmPoiCat(adfTravTime, 'avgTime', adfHex)
    dfMinTimeHex2PoiCatInCols = calc1AttribHexTo2kmPoiCat(adfTravTime, 'minTime', adfHex)
    dfNum2kmPOIsByCatInCols = calc1AttribHexTo2kmPoiCat(adfTravTime, 'nPOIs', adfHex)

    return adfTravTime, dfAvgTimeHex2PoiCatInCols, dfMinTimeHex2PoiCatInCols, dfNum2kmPOIsByCatInCols

# ======================================================================================================================
def calc1AttribHexTo2kmPoiCat(adfTravTime, attrib2Calc, adfHex):
    # calculates average travTime from each hex to POIs of all categories
    if attrib2Calc == 'avgTime':
        dfTimeHex2PoiCatInCols = adfTravTime[['hexId', 'travTime']].groupby(['hexId']).mean()
    elif attrib2Calc == 'minTime':
        dfTimeHex2PoiCatInCols = adfTravTime[['hexId', 'travTime']].groupby(['hexId']).min()
    else:
        dfTimeHex2PoiCatInCols = adfTravTime[['hexId', 'travTime']].groupby(['hexId']).count()
    dfTimeHex2PoiCatInCols.reset_index(inplace=True, drop=False)
    dfTimeHex2PoiCatInCols.rename(columns={'travTime': 'TAT_CA'}, inplace=True)

    # calculates average travTime from each hex to each POI category
    if attrib2Calc == 'avgTime':
        dfTimeHex2PoiCat = adfTravTime[['hexId', 'poiCat', 'travTime']].groupby(['hexId', 'poiCat']).mean()
    elif attrib2Calc == 'minTime':
        dfTimeHex2PoiCat = adfTravTime[['hexId', 'poiCat', 'travTime']].groupby(['hexId', 'poiCat']).min()
    else:
        dfTimeHex2PoiCat = adfTravTime[['hexId', 'poiCat', 'travTime']].groupby(['hexId', 'poiCat']).count()
    dfTimeHex2PoiCat.reset_index(inplace=True, drop=False)
    # transforms dfTimeHex2PoiCat so that each POI cat is a column
    for aCat in dfTimeHex2PoiCat['poiCat'].unique():
        adfSub = dfTimeHex2PoiCat.loc[dfTimeHex2PoiCat['poiCat'] == aCat]
        adfSub.drop(columns=['poiCat'], inplace=True)
        adfSub.rename(columns={'travTime': aCat}, inplace=True)
        dfTimeHex2PoiCatInCols = pd.merge(dfTimeHex2PoiCatInCols, adfSub, how='outer', on='hexId')

    # calculates average travTime from each hex to POIs of types 'TRUONG_MAM_NON'
    adfTravTimeSub = adfTravTime.loc[adfTravTime['poiType'] == 'TRUONG_MAM_NON']
    if attrib2Calc == 'avgTime':
        dfTimeHex2Kinder = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).mean()
    elif attrib2Calc == 'minTime':
        dfTimeHex2Kinder = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).min()
    else:
        dfTimeHex2Kinder = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).count()
    dfTimeHex2Kinder.reset_index(inplace=True, drop=False)
    dfTimeHex2Kinder.rename(columns={'travTime': 'MAM_NON'}, inplace=True)

    # calculates average travTime from each hex to POIs of types 'TRUONG_TH', 'TRUONG_THCS', 'TRUONG_THPT'
    adfTravTimeSub = adfTravTime.loc[adfTravTime['poiType'].isin(['TRUONG_TH', 'TRUONG_THCS', 'TRUONG_THPT'])]
    if attrib2Calc == 'avgTime':
        dfTimeHex2Schools = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).mean()
    elif attrib2Calc == 'minTime':
        dfTimeHex2Schools = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).min()
    else:
        dfTimeHex2Schools = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).count()
    dfTimeHex2Schools.reset_index(inplace=True, drop=False)
    dfTimeHex2Schools.rename(columns={'travTime': 'TRUONG_HOC'}, inplace=True)

    # calculates average travTime from each hex to POIs of types 'TRAM_XE_BUYT', 'TRAM_XE_BUYT_THUY', 'TRAM_METRO'
    adfTravTimeSub = adfTravTime.loc[
        adfTravTime['poiType'].isin(['TRAM_XE_BUYT', 'TRAM_XE_BUYT_THUY', 'TRAM_METRO'])]
    if attrib2Calc == 'avgTime':
        dfTimeHex2PublicTransport = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).mean()
    elif attrib2Calc == 'minTime':
        dfTimeHex2PublicTransport = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).min()
    else:
        dfTimeHex2PublicTransport = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).count()
    dfTimeHex2PublicTransport.reset_index(inplace=True, drop=False)
    dfTimeHex2PublicTransport.rename(columns={'travTime': 'GTCC'}, inplace=True)

    # merges dfTimeHex2PublicTransport, dfTimeHex2Schools, and dfTimeHex2Kinder to dfTimeHex2PoiCatInCols
    dfTimeHex2PoiCatInCols = pd.merge(dfTimeHex2PoiCatInCols, dfTimeHex2Kinder, on='hexId', how='left')
    dfTimeHex2PoiCatInCols = pd.merge(dfTimeHex2PoiCatInCols, dfTimeHex2Schools, on='hexId', how='left')
    dfTimeHex2PoiCatInCols = pd.merge(dfTimeHex2PoiCatInCols, dfTimeHex2PublicTransport, on='hexId', how='left')

    # replaces any empty cells in dfTimeHex2PoiCatInCols by the maximum value in dfTimeHex2PoiCatInCols
    # an empty cell in dfTimeHex2PoiCatInCols means there is no POI of the given category (the cell's column) within the
    # 2 km radius of the given hex (the cell's row). In such a case, we assume that the average walk time from the hex
    # centroid to POIs of the given category equals the longest known (calculated) walk time from any hex to a
    # POI category.
    if attrib2Calc == 'avgTime' or attrib2Calc == 'minTime':
        categoryCols = [acol for acol in dfTimeHex2PoiCatInCols.columns if acol != 'hexId']
        #maxKnownWalkTime = dfTimeHex2PoiCatInCols[categoryCols].max().max()  # max value of the max values in columns
        #dfTimeHex2PoiCatInCols.fillna(maxKnownWalkTime, inplace=True)
        for acol in categoryCols:
            maxThisCol = dfTimeHex2PoiCatInCols[acol].max()
            dfTimeHex2PoiCatInCols[acol].fillna(maxThisCol, inplace=True)
    else:
        dfTimeHex2PoiCatInCols.fillna(0, inplace=True)

    adfHex['wardDistHex'] = adfHex['ward'] + ' - ' + adfHex['district']
    dfTimeHex2PoiCatInCols = pd.merge(dfTimeHex2PoiCatInCols, adfHex[['hexagon_id', 'wardDistHex']], how='left',
                                      left_on='hexId', right_on='hexagon_id')
    dfTimeHex2PoiCatInCols.drop(columns=['hexagon_id'], inplace=True)

    return dfTimeHex2PoiCatInCols

# ======================================================================================================================
def getNumWalkablePOIsByCatFromHex(adfTravTime, adfHex,  adfPOIs):
    # uses only rows in adfTravTime that have travTime less than 15 minutes
    adfTravTime = adfTravTime.loc[adfTravTime['travTime'] <= const.fifteenMinsInSecs]

    # assigns category and type to each POI
    adfTravTime = pd.merge(adfTravTime, adfPOIs[['id2', 'poiType', 'poiCat']], how='left',
                           left_on='poiId', right_on='id2')
    adfTravTime.drop(columns=['id2'], inplace=True)

    # counts number of POIS of all categories within 15-min walk from each hex
    dfNum15MinsPOIsByCatInCols = adfTravTime[['hexId', 'travTime']].groupby(['hexId']).count()
    dfNum15MinsPOIsByCatInCols.reset_index(inplace=True, drop=False)
    dfNum15MinsPOIsByCatInCols.rename(columns={'travTime': 'TAT_CA'}, inplace=True)

    # counts the number of POIs of each category within 15-min walk from each hex
    dfNum15MinsPOIsByCat = adfTravTime[['hexId', 'poiCat', 'travTime']].groupby(['hexId', 'poiCat']).count()
    dfNum15MinsPOIsByCat.reset_index(inplace=True, drop=False)
    for aCat in dfNum15MinsPOIsByCat['poiCat'].unique():
        adfSub = dfNum15MinsPOIsByCat.loc[dfNum15MinsPOIsByCat['poiCat'] == aCat]
        adfSub.drop(columns=['poiCat'], inplace=True)
        adfSub.rename(columns={'travTime': aCat}, inplace=True)
        dfNum15MinsPOIsByCatInCols = pd.merge(dfNum15MinsPOIsByCatInCols, adfSub, how='outer', on='hexId')

    # counts the number of POIs of types 'TRUONG_MAM_NON' within 15-min walk from each hex
    adfTravTimeSub = adfTravTime.loc[adfTravTime['poiType'] == 'TRUONG_MAM_NON']
    dfNum15MinsKinder = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).count()
    dfNum15MinsKinder.reset_index(inplace=True, drop=False)
    dfNum15MinsKinder.rename(columns={'travTime': 'MAM_NON'}, inplace=True)

    # counts the number of POIs of types 'TRUONG_TH', 'TRUONG_THCS', 'TRUONG_THPT' within 15-min walk from each hex
    adfTravTimeSub = adfTravTime.loc[adfTravTime['poiType'].isin(['TRUONG_TH', 'TRUONG_THCS', 'TRUONG_THPT'])]
    dfNum15MinsSchools = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).count()
    dfNum15MinsSchools.reset_index(inplace=True, drop=False)
    dfNum15MinsSchools.rename(columns={'travTime': 'TRUONG_HOC'}, inplace=True)

    # counts the number of POIs of types 'TRAM_XE_BUYT', 'TRAM_XE_BUYT_THUY', 'TRAM_METRO' within 15-min walk
    adfTravTimeSub = adfTravTime.loc[adfTravTime['poiType'].isin(['TRAM_XE_BUYT', 'TRAM_XE_BUYT_THUY', 'TRAM_METRO'])]
    dfNum15MinsPublicTransport = adfTravTimeSub[['hexId', 'travTime']].groupby(['hexId']).count()
    dfNum15MinsPublicTransport.reset_index(inplace=True, drop=False)
    dfNum15MinsPublicTransport.rename(columns={'travTime': 'GTCC'}, inplace=True)

    # merges dfNum15MinsPublicTransport, dfNum15MinsSchools, and dfNum15MinsKinder to dfNum15MinsPOIsByCatInCols
    dfNum15MinsPOIsByCatInCols = pd.merge(dfNum15MinsPOIsByCatInCols, dfNum15MinsKinder, on='hexId', how='left')
    dfNum15MinsPOIsByCatInCols = pd.merge(dfNum15MinsPOIsByCatInCols, dfNum15MinsSchools, on='hexId', how='left')
    dfNum15MinsPOIsByCatInCols = pd.merge(dfNum15MinsPOIsByCatInCols, dfNum15MinsPublicTransport, on='hexId',
                                          how='left')

    # replaces missing values in dfNum15MinsPOIsByCatInCols by 0.
    # an empty cell in dfNum15MinsPOIsByCatInCols means there is no POI of the given category (the cell's column) within
    # the 15-min walk of the given hexagon (the cell's row). In such a case, we fill the cell with a value 0.
    dfNum15MinsPOIsByCatInCols.fillna(0, inplace=True)

    adfHex['wardDistHex'] = adfHex['ward'] + ' - ' + adfHex['district']
    dfNum15MinsPOIsByCatInCols = pd.merge(dfNum15MinsPOIsByCatInCols, adfHex[['hexagon_id', 'wardDistHex']],
                                           how='left', left_on='hexId', right_on='hexagon_id')
    dfNum15MinsPOIsByCatInCols.drop(columns=['hexagon_id'], inplace=True)

    return dfNum15MinsPOIsByCatInCols

# ======================================================================================================================
def processCensusData(adfPopAge):
    adfPopAge['wardDistCensus'] = adfPopAge['ward'] + ' - ' + adfPopAge['district']
    # gets the total population by ward
    adfTotal = adfPopAge[['wardDistCensus', 'total']].groupby(['wardDistCensus']).sum()
    adfTotal.reset_index(inplace=True, drop=False)

    # gets the population of 0-4 years old by ward
    adfSub = adfPopAge.loc[adfPopAge['ageHigh'] <= 4]
    adfU4 = adfSub[['wardDistCensus', 'total']].groupby(['wardDistCensus']).sum()
    adfU4.reset_index(inplace=True, drop=False)
    adfU4.rename(columns={'total': 'u4'}, inplace=True)

    # gets the population of 5-19 years old by ward
    adfSub = adfPopAge.loc[(adfPopAge['ageHigh'] > 4) & (adfPopAge['ageHigh'] <= 19)]
    adf5_19 = adfSub[['wardDistCensus', 'total']].groupby(['wardDistCensus']).sum()
    adf5_19.reset_index(inplace=True, drop=False)
    adf5_19.rename(columns={'total': '5_19'}, inplace=True)

    # gets the population of over 65 years old by ward
    adfSub = adfPopAge.loc[adfPopAge['ageLow'] >= 65]
    adfO65 = adfSub[['wardDistCensus', 'total']].groupby(['wardDistCensus']).sum()
    adfO65.reset_index(inplace=True, drop=False)
    adfO65.rename(columns={'total': 'o65'}, inplace=True)

    # merges them all together
    dfWardCensus = pd.merge(adfTotal, adfU4, on='wardDistCensus', how='outer')
    dfWardCensus = pd.merge(dfWardCensus, adf5_19, on='wardDistCensus', how='outer')
    dfWardCensus = pd.merge(dfWardCensus, adfO65, on='wardDistCensus', how='outer')

    return dfWardCensus

# ======================================================================================================================
def getAvgAccessAttrib2PoiCatByWard(adfAttribHex2PoiCatInCols, adfWardCensus, agdfWardArea):
    # calculates the average walk time to each poi category and to all poi categories for each ward
    dfAvgAccessAttrib2PoiCatByWard = adfAttribHex2PoiCatInCols[['wardDistHex', 'TAT_CA', '01_MUA_SAM', '02_TAI_CHINH',
                                                                '03_Y_TE', '04_GIAO_DUC', '05_HANH_CHINH',
                                                                '06_GIAO_THONG', '07_GIAI_TRI', 'MAM_NON', 'TRUONG_HOC',
                                                                'GTCC']].\
        groupby(['wardDistHex']).mean()
    # converts index which is 'wardDistHex' into a column
    dfAvgAccessAttrib2PoiCatByWard.reset_index(inplace=True, drop=False)

    # assigns a ward name (as in census data) to each ward
    dfAvgAccessAttrib2PoiCatByWard['wardDistCensus'] = dfAvgAccessAttrib2PoiCatByWard['wardDistHex'].map(
        const.wardMappingHex2Census)
    # assigns census data (total population, males, females, age groups) to each ward, using wardDistCensus as key
    dfAvgAccessAttrib2PoiCatByWard = pd.merge(dfAvgAccessAttrib2PoiCatByWard, adfWardCensus, on='wardDistCensus',
                                              how='left')

    dfAvgAccessAttrib2PoiCatByWard['wardDistGeoJson'] = dfAvgAccessAttrib2PoiCatByWard['wardDistHex'].map(
        const.wardMappingHex2Geojson)
    # assigns ward area (in m2) to each ward, using wardDistHex as key
    dfAvgAccessAttrib2PoiCatByWard = pd.merge(dfAvgAccessAttrib2PoiCatByWard, agdfWardArea, on='wardDistGeoJson',
                                              how='left')
    #dfAvgAccessAttrib2PoiCatByWard.drop(columns=['wardDistGeoJson'], inplace=True)

    return dfAvgAccessAttrib2PoiCatByWard

# ======================================================================================================================
def getAvgNum15MinPOIsByCatByWard(adfNum15MinsPOIsByCatInCols, adfWardCensus, agdfWardArea):
    # assign a ward (as in adfHex) to each hex id
    #adfHex['wardDistHex'] = adfHex['ward'] + ' - ' + adfHex['district']
    #adfNum15MinsPOIsByCatInCols = pd.merge(adfNum15MinsPOIsByCatInCols, adfHex[['hexagon_id', 'wardDistHex']],
    #                                       how='left', left_on='hexId', right_on='hexagon_id')
    #adfNum15MinsPOIsByCatInCols.drop(columns=['hexagon_id'], inplace=True)

    # calculates the average number of POIs of all categories within 15-min walk within each ward
    dfNum15MinsPOIsByCatByWard = adfNum15MinsPOIsByCatInCols[['wardDistHex', 'TAT_CA', '01_MUA_SAM', '02_TAI_CHINH',
                                                              '03_Y_TE', '04_GIAO_DUC', '05_HANH_CHINH',
                                                              '06_GIAO_THONG', '07_GIAI_TRI', 'MAM_NON', 'TRUONG_HOC',
                                                              'GTCC']].groupby(['wardDistHex']).mean()
    # converts index which is 'wardDistHex' into a column
    dfNum15MinsPOIsByCatByWard.reset_index(inplace=True, drop=False)

    # assigns a ward name (as in census data) to each ward
    dfNum15MinsPOIsByCatByWard['wardDistCensus'] = dfNum15MinsPOIsByCatByWard['wardDistHex'].map(
        const.wardMappingHex2Census)
    # assigns census data (total population, males, females, age groups) to each ward, using wardDistCensus as key
    dfNum15MinsPOIsByCatByWard = pd.merge(dfNum15MinsPOIsByCatByWard, adfWardCensus, on='wardDistCensus', how='left')

    dfNum15MinsPOIsByCatByWard['wardDistGeoJson'] = dfNum15MinsPOIsByCatByWard['wardDistHex'].map(
        const.wardMappingHex2Geojson)
    # assigns ward area (in m2) to each ward, using wardDistHex as key
    dfNum15MinsPOIsByCatByWard = pd.merge(dfNum15MinsPOIsByCatByWard, agdfWardArea, on='wardDistGeoJson', how='left')
    #dfNum15MinsPOIsByCatByWard.drop(columns=['wardDistGeoJson'], inplace=True)

    return dfNum15MinsPOIsByCatByWard
