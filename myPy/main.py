import pandas as pd
import json
from geopy.distance import geodesic
import pickle
import time
import os

import constants as const
import preprocessing
import travelTimeCalculator as travTimeCalc
import postprocessing
import plottingHexagons
import plottingWards
import plottingWardsWithCensus

import warnings
warnings.simplefilter(action='ignore', category=FutureWarning)

def preprocess():
    # fetches all POIS from csv files ----------------------------------------------------------------------------------
    dfAllPOIs = preprocessing.fetchAllPOIs()
    dfAllPOIs.to_csv('../data/dfAllPOIs.csv', index=False)
    with open('../data/dfAllPOIs.pkl', 'wb') as f:
        pickle.dump(dfAllPOIs, f)

    # fetches the hexagons, and creates a list of all POIS within 2km of each hexagon.
    # notes that some hexagon has no POIs within 2km -------------------------------------------------------------------
    dfHex = pd.read_excel('../data/HCMC_Hexagon_Data_Processed.xlsx')
    dfHex['poisWithin2km'] = dfHex.apply(
        lambda hexRow: preprocessing.findPOIsWithinRadius(hexRow['latitude'], hexRow['longitude'], dfAllPOIs,
                                                          const.walkGeoFenceRadius), axis=1)
    dfHex.to_csv('../data/hexagonPOIs2km.csv', index=False)
    with open('../data/hexagonPOIs2km.pkl', 'wb') as f:
        pickle.dump(dfHex,f)
    print(dfHex[['hexagon_id', 'poisWithin2km']].head())
    # tests if POIs surrounding a hexagon are indeed within its 2km radius
    print(dfHex[['hexagon_id', 'poisWithin2km']].head())
    preprocessing.testDistanceHex2POIs(dfHex, dfAllPOIs)

    # finds the POIS within 100 m of each POI --------------------------------------------------------------------------
    dfAllPOIs['nearbyPOIs'] = dfAllPOIs.apply(
        lambda poiRow: preprocessing.findPOIsWithín1POINeighbourhood(poiRow.id2, poiRow.lat, poiRow.long, dfAllPOIs,
                                                                     const.poiNeighbourhoodRadius), axis=1)
    dfAllPOIs.to_csv('../data/dfAllPOIs_1.csv', index=False)
    with open('../data/dfAllPOIs_1.pkl', 'wb') as f:
        pickle.dump(dfAllPOIs, f)
    # tests if POIs surrounding a POI are indeed within its 100 m radius
    print('\n')
    print(dfAllPOIs[['id2', 'nearbyPOIs']].head())
    preprocessing.testDistancePOI2POIs(dfAllPOIs)

# ======================================================================================================================
def calcTravTimes(adfHex, adfAllPOIs):
    # calculates travel time to POIs of each hexagon -------------------------------------------------------------------
    tik = time.time()
    #excludedHexList = [294, 361, 445, 892, 1226, 1372, 1448, 1755, 1765, 2118, 2165, 2224, 2242, 2374, 2448, 2462,
    #                   3031, 3610, 3860, 3940, 4046, 4136, 4541, 4664, 4674, 4778, 5161, 5490, 5559, 6389]
    aDistrict = 'Huyện Cần Giờ'
    wardList = ['Thị Trấn Cần Thạnh - Huyện Cần Giờ',
                'Xã An Thới Đông - Huyện Cần Giờ',
                'Xã Bình Khánh - Huyện Cần Giờ',
                'Xã Long Hòa - Huyện Cần Giờ',
                'Xã Lý Nhơn - Huyện Cần Giờ',
                'Xã Tam Thôn Hiệp - Huyện Cần Giờ',
                'Xã Thạnh An - Huyện Cần Giờ',
                ]
    for aWard in wardList:
        atime2POIsByHex, adfTime2POIsByHex, adfNumAPIcallsByHex, dfReqJsonByHexPoiPair = \
            travTimeCalc.calcTravelTimeFromHexagons(adfHex, adfAllPOIs, aWard=aWard)

        aWardOutputsPath = '../outputs/byWards/%s/%s' % (aDistrict, aWard)
        if not os.path.exists(aWardOutputsPath):
            os.makedirs(aWardOutputsPath)

        with open('%s/time2POIsByHex.pkl' % aWardOutputsPath, 'wb') as f:
            pickle.dump(atime2POIsByHex, f)
        adfTime2POIsByHex.to_csv('%s/dfTime2POIsByHex.csv' % aWardOutputsPath, index=False)
        with open('%s/dfTime2POIsByHex.pkl' % aWardOutputsPath, 'wb') as f:
            pickle.dump(adfTime2POIsByHex, f)
        adfNumAPIcallsByHex.to_csv('%s/dfNumAPIcallsByHex.csv' % aWardOutputsPath, index=False)
        with open('%s/dfNumAPIcallsByHex.pkl' % aWardOutputsPath, 'wb') as f:
            pickle.dump(adfNumAPIcallsByHex, f)
        with open('%s/dfReqJsonByHexPoiPair.pkl' % aWardOutputsPath, 'wb') as f:
            pickle.dump(dfReqJsonByHexPoiPair, f)
        print('\tcompleted preprocessing.calcTravelTimeFromHexagons in %.2f' % (time.time() - tik))

        # tests if number of POIs that have travel time calculated equals the number of POIs within 2km of each hex ----
        adfHexByPOIsCalc = pd.DataFrame()
        for hexId, dfTime2POIs in atime2POIsByHex.items():
            adfHexByPOIsCalc = pd.concat([adfHexByPOIsCalc,
                                          pd.DataFrame({'hexId': [hexId], 'nPOIsCalc': [dfTime2POIs.shape[0]]})])
        adfHexByPOIsCalc.to_csv('%s/dfHexByPOIsCalc.csv' % aWardOutputsPath, index=False)


# ======================================================================================================================
if __name__ == '__main__':
    # preprocessing
    #preprocess()
    with open('../data/hexagonPOIs2km.pkl', 'rb') as f:
        dfHex = pickle.load(f)
    with open('../data/dfAllPOIs_1.pkl', 'rb') as f:
        dfAllPOIs = pickle.load(f)

    # for each ward, calculating the walk time from each hex centroid to POIs within its 2 km radius
    '''calcTravTimes(dfHex, dfAllPOIs)'''

    # combines the results from each ward
    '''wardList = list(const.wardDistMapping.keys())
    dfTime2POIsByHex = pd.DataFrame()
    for aWard in wardList:
        aDistrict = aWard.split(' - ')[1]
        if os.path.exists('../outputs/byWards/%s/%s' % (aDistrict, aWard)):
            adf = pd.read_csv('../outputs/byWards/%s/%s/dfTime2POIsByHex.csv' % (aDistrict, aWard))
            dfTime2POIsByHex = pd.concat([dfTime2POIsByHex,adf])'''

    # postprocessing for number of and time to POIs within 2km of each hexagon
    '''dfTimeHex2POIsByCat, dfAvgTimeHex2PoiCatInCols, dfMinTimeHex2PoiCatInCols, dfNum2kmPOIsByCatInCols = \
        postprocessing.calcTravAttribsHexTo2kmPoiCat(dfTime2POIsByHex, dfHex, dfAllPOIs)
    dfTimeHex2POIsByCat.to_csv('../outputs/postprocessing/hexagons/dfTimeHex2POIsByCat.csv', index=False)
    dfAvgTimeHex2PoiCatInCols.to_csv('../outputs/postprocessing/hexagons/dfAvgTimeHex2PoiCatInCols.csv', index=False)
    dfMinTimeHex2PoiCatInCols.to_csv('../outputs/postprocessing/hexagons/dfMinTimeHex2PoiCatInCols.csv', index=False)
    dfNum2kmPOIsByCatInCols.to_csv('../outputs/postprocessing/hexagons/dfNum2kmPOIsByCatInCols.csv', index=False)
    #dfTimeHex2POIsByCat, dfTimeHex2PoiCatInCols = \
    #    postprocessing.getWalkTime2POIsByCatFromHex(dfTime2POIsByHex, dfHex, dfAllPOIs)
    #dfTimeHex2POIsByCat.to_csv('../outputs/postprocessing/dfTimeHex2POIsByCat.csv', index=False)
    #dfTimeHex2PoiCatInCols.to_csv('../outputs/postprocessing/dfTimeHex2PoiCatInCols.csv', index=False)
    # postprocessing for number of POIs within 15-min walk of each hexagon
    dfNum15MinPOIsByCatInCols = postprocessing.getNumWalkablePOIsByCatFromHex(dfTime2POIsByHex, dfHex, dfAllPOIs)
    dfNum15MinPOIsByCatInCols.to_csv('../outputs/postprocessing/hexagons/dfNum15MinPOIsByCatInCols.csv', index=False)'''

    # calcs demographic attributes of each ward, including total population, and number of people in some age groups
    '''dfWardCensus = postprocessing.processCensusData(pd.read_csv('../data/populationAge_v1.csv'))
    #dfWardCensus.to_csv('dfWardCensus.csv')'''

    # calcs area of each ward based on its (geospatial) polygon
    '''gdfWardArea = postprocessing.calcWardArea('../data/wardGeoJson')
    #gdfWardArea.to_csv('gdfWardArea.csv')'''
    
    # postprocessing for wards
    '''#dfAvgTimeHex2PoiCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfAvgTimeHex2PoiCatInCols.csv')
    dfAvgTimeWard2PoiCat = \
        postprocessing.getAvgAccessAttrib2PoiCatByWard(dfAvgTimeHex2PoiCatInCols, dfWardCensus, gdfWardArea)
    dfAvgTimeWard2PoiCat.to_csv('../outputs/postprocessing/wards/dfAvgTimeWard2PoiCat.csv', index=False)
    #dfMinTimeHex2PoiCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfMinTimeHex2PoiCatInCols.csv')
    dfMinTimeWard2PoiCat = \
        postprocessing.getAvgAccessAttrib2PoiCatByWard(dfMinTimeHex2PoiCatInCols, dfWardCensus, gdfWardArea)
    dfMinTimeWard2PoiCat.to_csv('../outputs/postprocessing/wards/dfMinTimeWard2PoiCat.csv', index=False)
    #dfNum2kmPOIsByCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfNum2kmPOIsByCatInCols.csv')
    dfNum2kmPOIsByCatByWard = \
        postprocessing.getAvgAccessAttrib2PoiCatByWard(dfNum2kmPOIsByCatInCols, dfWardCensus, gdfWardArea)
    dfNum2kmPOIsByCatByWard.to_csv('../outputs/postprocessing/wards/dfNum2kmPOIsByCatByWard.csv', index=False)
    #dfNum15MinPOIsByCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfNum15MinPOIsByCatInCols.csv')
    dfNum15MinPOIsByCatByWard = \
        postprocessing.getAvgNum15MinPOIsByCatByWard(dfNum15MinPOIsByCatInCols, dfWardCensus, gdfWardArea)
    dfNum15MinPOIsByCatByWard.to_csv('../outputs/postprocessing/wards/dfNum15MinPOIsByCatByWard.csv', index=False)'''

    # makes map plots
    dfHexWithPolygon = plottingHexagons.matchHexIdWithPolygon('../data/HCMC_Hexagon_Centroids.csv', dfHex)
    #dfHexWithPolygon.to_csv('../data/dfHexWithPolygon.csv', index=False)
    with open('../data/dfHexWithPolygon.pkl', 'wb') as f:
        pickle.dump(dfHexWithPolygon, f)
    print(type(dfHexWithPolygon))

    '''dfAvgTimeHex2PoiCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfAvgTimeHex2PoiCatInCols.csv')
    plottingHexagons.plotHexagons(dfHexWithPolygon, dfAvgTimeHex2PoiCatInCols, dfAllPOIs,
                                  '../outputs/mapplots', attribType='avgTimeTo2kmPOIs')
    
    dfMinTimeHex2PoiCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfMinTimeHex2PoiCatInCols.csv')
    plottingHexagons.plotHexagons(dfHexWithPolygon, dfMinTimeHex2PoiCatInCols, dfAllPOIs,
                                  '../outputs/mapplots', attribType='minTimeTo2kmPOIs')
    
    dfNum2kmPOIsByCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfNum2kmPOIsByCatInCols.csv')
    plottingHexagons.plotHexagons(dfHexWithPolygon, dfNum2kmPOIsByCatInCols, dfAllPOIs,
                                  '../outputs/mapplots', attribType='numPOIsIn2km')'''
    
    dfNum15MinPOIsByCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfNum15MinPOIsByCatInCols.csv')
    plottingHexagons.plotHexagons(dfHexWithPolygon, dfNum15MinPOIsByCatInCols, dfAllPOIs,
                                  '../outputs/mapplots', attribType='numPOIsIn15MinWalk')

    # makes bar plots of accessibility measures by ward
    '''dfAvgTimeHex2PoiCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfAvgTimeHex2PoiCatInCols.csv')
    dfAvgTimeWard2PoiCat = pd.read_csv('../outputs/postprocessing/wards/dfAvgTimeWard2PoiCat.csv')
    plottingWards.mkBoxplotAccessAtribByWard(dfAvgTimeHex2PoiCatInCols, dfAvgTimeWard2PoiCat, 20,
                                             '../outputs/barplots', 'avgTimeTo2kmPOIs')

    dfMinTimeHex2PoiCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfMinTimeHex2PoiCatInCols.csv')
    dfMinTimeWard2PoiCat = pd.read_csv('../outputs/postprocessing/wards/dfMinTimeWard2PoiCat.csv')
    plottingWards.mkBoxplotAccessAtribByWard(dfMinTimeHex2PoiCatInCols, dfMinTimeWard2PoiCat, 20,
                                             '../outputs/barplots', 'minTimeTo2kmPOIs')

    dfNum2kmPOIsByCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfNum2kmPOIsByCatInCols.csv')
    dfNum2kmPOIsByCatByWard = pd.read_csv('../outputs/postprocessing/wards/dfNum2kmPOIsByCatByWard.csv')
    plottingWards.mkBoxplotAccessAtribByWard(dfNum2kmPOIsByCatInCols, dfNum2kmPOIsByCatByWard, 20,
                                             '../outputs/barplots', 'numPOIsIn2km')

    dfNum15MinPOIsByCatInCols = pd.read_csv('../outputs/postprocessing/hexagons/dfNum15MinPOIsByCatInCols.csv')
    dfNum15MinPOIsByCatByWard = pd.read_csv('../outputs/postprocessing/wards/dfNum15MinPOIsByCatByWard.csv')
    plottingWards.mkBoxplotAccessAtribByWard(dfNum15MinPOIsByCatInCols, dfNum15MinPOIsByCatByWard, 20,
                                             '../outputs/barplots', 'numPOIsIn15MinWalk')'''

    # makes scatter plots of accessibility measures by ward population and by ward population density
    '''dfAvgTimeWard2PoiCat = pd.read_csv('../outputs/postprocessing/wards/dfAvgTimeWard2PoiCat.csv')
    plottingWardsWithCensus.mkScatterPlots(dfAvgTimeWard2PoiCat, '../outputs/scatterplots', 'avgTimeTo2kmPOIs')

    dfMinTimeWard2PoiCat = pd.read_csv('../outputs/postprocessing/wards/dfMinTimeWard2PoiCat.csv')
    plottingWardsWithCensus.mkScatterPlots(dfMinTimeWard2PoiCat, '../outputs/scatterplots', 'minTimeTo2kmPOIs')

    dfNum2kmPOIsByCatByWard = pd.read_csv('../outputs/postprocessing/wards/dfNum2kmPOIsByCatByWard.csv')
    plottingWardsWithCensus.mkScatterPlots(dfNum2kmPOIsByCatByWard, '../outputs/scatterplots', 'numPOIsIn2km')

    dfNum15MinPOIsByCatByWard = pd.read_csv('../outputs/postprocessing/wards/dfNum15MinPOIsByCatByWard.csv')
    plottingWardsWithCensus.mkScatterPlots(dfNum15MinPOIsByCatByWard, '../outputs/scatterplots', 'numPOIsIn15MinWalk')
    '''

    # makes scatter plot of Y_TE by total population, by population density, by number of people over 65, and
    # by proportion of people over 65 (over the total population)


    # test area --------------------------------------------------------------------------------------------------------

    print('yay')
