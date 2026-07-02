import pandas as pd
import random
from geopy.distance import geodesic
import json

import constants as const

# ======================================================================================================================
def extractTextBetweenSquareParentheses(aStr):
    fr = aStr.find('[')
    to = aStr.find(']')
    if fr == -1 or to == -1:
        return ''
    else:
        return aStr[fr+1:to]

# ======================================================================================================================
def fetchAllPOIs():
    commonColumns = []
    for poiCat, poiTypes in const.poiCategories.items():
        for apoiType in poiTypes:
            with open('../data/%s/%s.json' % (poiCat, apoiType), 'r') as f:
                rawJson = json.load(f)

            dfPOIs = pd.DataFrame()
            for aPOI in rawJson['data']:
                for k, v in aPOI.items():
                    aPOI[k] = [v]
                adfPOI = pd.DataFrame.from_dict(aPOI)
                dfPOIs = pd.concat([dfPOIs, adfPOI])

            dfPOIs['vitritrenbando'] = dfPOIs['vitritrenbando'].apply(lambda x: extractTextBetweenSquareParentheses(x))
            dfPOIs['long'] = dfPOIs['vitritrenbando'].apply(lambda x: float(x.split(',')[0]))
            dfPOIs['lat'] = dfPOIs['vitritrenbando'].apply(lambda x: float(x.split(',')[1]))

            dfPOIs['poiCat'] = poiCat
            dfPOIs['poiType'] = apoiType

            if apoiType == 'KHU_DU_LICH':
                dfPOIs['diachi'] = dfPOIs['sonha'] + ' - ' + dfPOIs['duong']
                dfPOIs.rename(columns={'phuong': 'phuongxa', 'quan': 'thanhphoquanhuyen'}, inplace=True)
            elif apoiType == 'TRAM_XE_DAP':
                dfPOIs.rename(columns={'quanhuyen': 'thanhphoquanhuyen'}, inplace=True)
            elif apoiType == 'TRAM_XE_BUYT':
                dfPOIs['phuongxa'] = ''
                dfPOIs['thanhphoquanhuyen'] = ''
                dfPOIs['diachi'] = ''
            elif apoiType == 'TRAM_XANG':
                dfPOIs.rename(columns={'PhuongXa': 'phuongxa', 'QuanHuyen': 'thanhphoquanhuyen'}, inplace=True)
            elif apoiType == 'TRUNG_TAM_GDTX':
                dfPOIs.rename(columns={'quanhuyen': 'thanhphoquanhuyen'}, inplace=True)

            dfPOIs.to_csv('../data/%s/%s.csv' % (poiCat, apoiType), index=False)

            if len(commonColumns) == 0:
                commonColumns = dfPOIs.columns.tolist()
            else:
                commonColumns = list(set(commonColumns).intersection(dfPOIs.columns.tolist()))
    # print(commonColumns)

    adfAllPOIs = pd.DataFrame()
    for poiCat, poiTypes in const.poiCategories.items():
        for apoiType in poiTypes:
            dfPOIs = pd.read_csv('../data/%s/%s.csv' % (poiCat, apoiType))
            adfAllPOIs = pd.concat([adfAllPOIs, dfPOIs[commonColumns]])
    adfAllPOIs.reset_index(inplace=True, drop=True)  # resets the index
    adfAllPOIs.reset_index(inplace=True, names='id2')  # uses the new index as value for column id2

    return adfAllPOIs

# ======================================================================================================================
def findPOIsWithinRadius(aLat, aLong, adfPOIs, aRadius):
    def calcDistInMetres(apoiRow):
        apoiCoords = (apoiRow['lat'], apoiRow['long'])
        return geodesic(hexCentroidCoords, apoiCoords).m

    # fetches the coordinates of the hexagon centroid
    hexCentroidCoords = (aLat, aLong)
    # calculates the distance from each poi to the hexagon centroid
    adfPOIs['metres2HexCentroid'] = adfPOIs.apply(lambda poiRow: calcDistInMetres(poiRow), axis=1)
    # keeps only POIs that are within aRadius of the hex centroid
    adfSelPOIs = adfPOIs.loc[adfPOIs['metres2HexCentroid'] <= aRadius]

    return adfSelPOIs['id2'].to_list()

# ======================================================================================================================
def findPOIsWithín1POINeighbourhood(apoiId, apoiLat, apoiLong, adfPOIs, aRadius):
    adfOtherPOIs = adfPOIs.loc[adfPOIs.id2 != apoiId]

    def calcDistInMetres(apoiRow):
        return geodesic((apoiLat, apoiLong), (apoiRow['lat'], apoiRow['long'])).m

    adfOtherPOIs['metres2ThePOI'] = adfOtherPOIs.apply(lambda poiRow: calcDistInMetres(poiRow), axis=1)
    # keeps only POIs that are within aRadius of the hex centroid
    adfSelPOIs = adfOtherPOIs.loc[adfOtherPOIs['metres2ThePOI'] <= aRadius]

    return adfSelPOIs['id2'].to_list()

# ======================================================================================================================
def testDistanceHex2POIs(adfHex, adfPOIs):
    adfHex.reset_index(inplace=True, drop=True)  # reset the index, not keeping the old index as a column
    # randomly picks an index
    aRandInt = random.randint(1, adfHex.shape[0])
    # fetches the coordinates of the selected hex
    hexCentroidCoords = (adfHex.at[aRandInt,'latitude'], adfHex.at[aRandInt,'longitude'])
    # fetches the list of POI IDs within 2km radius of the selected hex
    poiList = adfHex.at[aRandInt, 'poisWithin2km']

    if len(poiList) == 0:
        print('selected hex id %d, nPOIs %d, maxDist N/A' % (adfHex.at[aRandInt, 'hexagon_id'], len(poiList)))
    else:
        metres2POIs = []
        for apoi in poiList:
            apoiLat = adfPOIs.loc[adfPOIs['id2'] == apoi]['lat'].values[0]
            apoiLong = adfPOIs.loc[adfPOIs['id2'] == apoi]['long'].values[0]
            apoiCoords = (apoiLat, apoiLong)
            distInMetres = geodesic(hexCentroidCoords, apoiCoords).m
            #print('\t%d, %.2f' % (apoi, distInMetres))
            metres2POIs.append(distInMetres)

        #print('len(metres2POIs) %d' % len(metres2POIs))
        #print(metres2POIs)

        print('selected hex id %d, nPOIs %d, maxDist %.2f m' %
              (adfHex.at[aRandInt,'hexagon_id'], len(poiList), max(metres2POIs)))

# ======================================================================================================================
def testDistancePOI2POIs(adfPOIs):
    adfPOIs.reset_index(inplace=True, drop=True)  # reset the index, not keeping the old index as a column
    aRandInt = random.randint(1, adfPOIs.shape[0])  # randomly picks an index
    # fetches the coordinates of the selected poi
    thePOICoords = (adfPOIs.at[aRandInt, 'lat'], adfPOIs.at[aRandInt, 'long'])
    # fetches the list of POI IDs within 2km radius of the selected hex
    poiList = adfPOIs.at[aRandInt, 'nearbyPOIs']

    if len(poiList) == 0:
        print('selected poi id2 %d, nPOIs %d, maxDist N/A' % (adfPOIs.at[aRandInt, 'id2'], len(poiList)))
    else:
        metres2POIs = []
        for apoi in poiList:
            apoiLat = adfPOIs.loc[adfPOIs['id2'] == apoi]['lat'].values[0]
            apoiLong = adfPOIs.loc[adfPOIs['id2'] == apoi]['long'].values[0]
            apoiCoords = (apoiLat, apoiLong)
            distInMetres = geodesic(thePOICoords, apoiCoords).m
            # print('\t%d, %.2f' % (apoi, distInMetres))
            metres2POIs.append(distInMetres)

        print('selected poi id %d, nPOIs %d, maxDist %.2f m' %
              (adfPOIs.at[aRandInt, 'id2'], len(poiList), max(metres2POIs)))


