import pandas as pd
import random
import requests
from bs4 import BeautifulSoup
import json
import pickle
from geopy.distance import geodesic

import constants as const

# ======================================================================================================================
def calcTravTime2POIUsingAPI(p1Lat, p1Long, p2Lat, p2Long):
    travTimeRequestURL = '%s&point=%s,%s&point=%s,%s&vehicle=%s' % \
                         (const.travTimeRequestTemplate, p1Lat, p1Long, p2Lat, p2Long, const.travModeFoot)
    req = requests.get(travTimeRequestURL)
    #with open('req.pkl', 'rb') as f:
    #    req = pickle.load(f)

    #print(req.text)
    reqJson = req.json()
    travTime = reqJson['paths'][0]['time']

    return round(travTime/1000), reqJson  # converts the returned total travel time in milliseconds to seconds

# ======================================================================================================================
def calcTravelTimeFromHexagons(adfAllHexes, adfPOIs, aWard, excludedHexList=[]):
    # gets the subset of hexagons corresponding to aDistrict
    adfAllHexes['wardDistHex'] = adfAllHexes['ward'] + ' - ' + adfAllHexes['district']
    adfHex = adfAllHexes.loc[adfAllHexes['wardDistHex'] == aWard]
    #print(adfAllHexes['wardDistHex'].unique())
    print('%s, %d hexagons' % (aWard, adfHex.shape[0]))

    time2POIsByHex = {}
    dfReqJsonByHexPoiPair = pd.DataFrame()
    dfNumAPIcallsByHex = pd.DataFrame()
    hexCounts = 0
    for idx,hexRow in adfHex.iterrows():
        hexId = hexRow.hexagon_id
        if hexId in excludedHexList:
            continue

        hexLat = hexRow.latitude
        hexLong = hexRow.longitude
        poisWithin2km = hexRow.poisWithin2km

        dfTime2POIs = pd.DataFrame(columns=['poiId', 'travTime', 'apiUsed'])
        countAPIcalls = 0
        for apoi in poisWithin2km:
            if apoi not in dfTime2POIs['poiId'].unique().tolist():  # if travel time to apoi has not been calculated
                # calculates travel time to apoi using API
                countAPIcalls += 1
                apoiLat = adfPOIs.loc[adfPOIs['id2'] == apoi]['lat'].values[0]
                apoiLong = adfPOIs.loc[adfPOIs['id2'] == apoi]['long'].values[0]
                travTimeHex2POI, reqJson = calcTravTime2POIUsingAPI(str(hexLat), str(hexLong),
                                                                    str(apoiLat), str(apoiLong))
                dfReqJsonByHexPoiPair = pd.concat([dfReqJsonByHexPoiPair, pd.DataFrame({'hexId': [hexId],
                                                                                        'poiId': [apoi],
                                                                                        'reqJson': [reqJson]})])
                distHex2POI = geodesic((hexLat, hexLong), (apoiLat, apoiLong)).m
                dfTime2POIs = pd.concat([dfTime2POIs, pd.DataFrame({'poiId': [apoi],
                                                                    'travTime': [travTimeHex2POI],
                                                                    'apiUsed': [1]})])

                # estimates the travel time to POIs nearby apoi, if these nearby POIs are not in dfTime2POIs
                otherPOIsIn2km = [x for x in poisWithin2km if x != apoi]
                nearbyPOIs = adfPOIs.loc[adfPOIs.id2 == apoi]['nearbyPOIs'].values[0]
                nearbyPOIsIn2km = list(set(otherPOIsIn2km).intersection(nearbyPOIs))
                for aNearbyPOI in nearbyPOIsIn2km:
                    if aNearbyPOI not in dfTime2POIs['poiId'].unique().tolist():
                        aNearbyPOILat = adfPOIs.loc[adfPOIs['id2'] == aNearbyPOI]['lat'].values[0]
                        aNearbyPOILong = adfPOIs.loc[adfPOIs['id2'] == aNearbyPOI]['long'].values[0]
                        distHex2NearbyPOI = geodesic((hexLat, hexLong), (aNearbyPOILat, aNearbyPOILong)).m
                        travTimeHex2NearbyPOI = round(distHex2NearbyPOI / distHex2POI * travTimeHex2POI)
                        dfTime2POIs = pd.concat([dfTime2POIs, pd.DataFrame({'poiId': [aNearbyPOI],
                                                                            'travTime': [travTimeHex2NearbyPOI],
                                                                            'apiUsed': [0]})])

        dfTime2POIs.reset_index(inplace=True, drop=True)
        time2POIsByHex[hexId] = dfTime2POIs
        dfNumAPIcallsByHex = pd.concat([dfNumAPIcallsByHex, pd.DataFrame({'hexId': [hexId],
                                                                          'nAPIcalls': [countAPIcalls],
                                                                          'nPOIs': [len(poisWithin2km)]})])
        hexCounts += 1
        print('\tcompleted hex %d (%d/%d)' % (hexId, hexCounts, adfHex.shape[0]))
        #if hexCounts == 3:
        #    break

    dfTime2POIsByHex = pd.DataFrame()
    for hexId, dfTime2POIs in time2POIsByHex.items():
        dfTime2POIs['hexId'] = hexId
        dfTime2POIsByHex = pd.concat([dfTime2POIsByHex, dfTime2POIs])
    dfTime2POIsByHex.reset_index(inplace=True, drop=True)

    return time2POIsByHex, dfTime2POIsByHex, dfNumAPIcallsByHex, dfReqJsonByHexPoiPair
