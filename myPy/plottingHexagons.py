import geopandas as gpd
import pandas as pd
import os
import pickle

import branca
import folium
from folium import FeatureGroup, LayerControl, Map, TileLayer, CircleMarker, Circle, \
    GeoJson, features, Marker, Icon, PolyLine
from folium.plugins import BeautifyIcon, MarkerCluster

import constants as const

poiCatDescs = {'01_MUA_SAM': {'hexFeatureGroup': 'Khả năng tiếp cận POI Mua sắm',
                              'poiFeatureGroup': 'POI Mua sắm',
                              'aliasAvgMinsTo2kmPOIs': 'Số phút đến các POI Mua sắm trong bán kính 2km',
                              'aliasMinMinsTo2kmPOIs': 'Số phút đến POI Mua sắm gần nhất',
                              'aliasNumPOIsIn2km': 'Số POI Mua sắm trong bán kính 2km',
                              'aliasNumPOIsIn15MinWalk': 'Số POI Mua sắm trong bán kính 15 phút đi bộ'},
               '02_TAI_CHINH': {'hexFeatureGroup': 'Khả năng tiếp cận POI Tài chính',
                                'poiFeatureGroup': 'POI Tài chính',
                                'aliasAvgMinsTo2kmPOIs': 'Số phút đến các POI Tài chính trong bán kính 2km',
                                'aliasMinMinsTo2kmPOIs': 'Số phút đến POI Tài chính gần nhất',
                                'aliasNumPOIsIn2km': 'Số POI Tài chính trong bán kính 2km',
                                'aliasNumPOIsIn15MinWalk': 'Số POI Tài chính trong bán kính 15 phút đi bộ'},
               '03_Y_TE': {'hexFeatureGroup': 'Khả năng tiếp cận POI Y tế',
                           'poiFeatureGroup': 'POI Y tế',
                           'aliasAvgMinsTo2kmPOIs': 'Số phút đến các POI Y tế trong bán kính 2km',
                           'aliasMinMinsTo2kmPOIs': 'Số phút đến POI Y tế gần nhất',
                           'aliasNumPOIsIn2km': 'Số POI Y tế trong bán kính 2km',
                           'aliasNumPOIsIn15MinWalk': 'Số POI Y tế trong bán kính 15 phút đi bộ'},
               '04_GIAO_DUC': {'hexFeatureGroup': 'Khả năng tiếp cận POI Giáo dục',
                               'poiFeatureGroup': 'POI Giáo dục',
                               'aliasAvgMinsTo2kmPOIs': 'Số phút đến các POI Giáo dục trong bán kính 2km',
                               'aliasMinMinsTo2kmPOIs': 'Số phút đến POI Giáo dục gần nhất',
                               'aliasNumPOIsIn2km': 'Số POI Giáo dục trong bán kính 2km',
                               'aliasNumPOIsIn15MinWalk': 'Số POI Giáo dục trong bán kính 15 phút đi bộ'},
               '05_HANH_CHINH': {'hexFeatureGroup': 'Khả năng tiếp cận POI Hành chính',
                                 'poiFeatureGroup': 'POI Hành chính',
                                 'aliasAvgMinsTo2kmPOIs': 'Số phút đến các POI Hành chính trong bán kính 2km',
                                 'aliasMinMinsTo2kmPOIs': 'Số phút đến POI Hành chính gần nhất',
                                 'aliasNumPOIsIn2km': 'Số POI Hành chính trong bán kính 2km',
                                 'aliasNumPOIsIn15MinWalk': 'Số POI Hành chính trong bán kính 15 phút đi bộ'},
               '06_GIAO_THONG': {'hexFeatureGroup': 'Khả năng tiếp cận POI Giao thông',
                                 'poiFeatureGroup': 'POI Giao thông',
                                 'aliasAvgMinsTo2kmPOIs': 'Số phút đến các POI Giao thông trong bán kính 2km',
                                 'aliasMinMinsTo2kmPOIs': 'Số phút đến POI Giao thông gần nhất',
                                 'aliasNumPOIsIn2km': 'Số POI Giao thông trong bán kính 2km',
                                 'aliasNumPOIsIn15MinWalk': 'Số POI Giao thông trong bán kính 15 phút đi bộ'},
               '07_GIAI_TRI': {'hexFeatureGroup': 'Khả năng tiếp cận POI Giải trí',
                               'poiFeatureGroup': 'POI Giải trí',
                               'aliasAvgMinsTo2kmPOIs': 'Số phút đến các POI Giải trí trong bán kính 2km',
                               'aliasMinMinsTo2kmPOIs': 'Số phút đến POI Giải trí gần nhất',
                               'aliasNumPOIsIn2km': 'Số POI Giải trí trong bán kính 2km',
                               'aliasNumPOIsIn15MinWalk': 'Số POI Giải trí trong bán kính 15 phút đi bộ'},
               'MAM_NON': {'hexFeatureGroup': 'Khả năng tiếp cận Trường mầm non',
                           'poiFeatureGroup': 'Trường mầm non',
                           'aliasAvgMinsTo2kmPOIs': 'Số phút đến các Trường mầm non trong bán kính 2km',
                           'aliasMinMinsTo2kmPOIs': 'Số phút đến Trường mầm non gần nhất',
                           'aliasNumPOIsIn2km': 'Số Trường mầm non trong bán kính 2km',
                           'aliasNumPOIsIn15MinWalk': 'Số Trường mầm non trong bán kính 15 phút đi bộ'},
               'TRUONG_HOC': {'hexFeatureGroup': 'Khả năng tiếp cận Trường phổ thông',
                              'poiFeatureGroup': 'Trường phổ thông',
                              'aliasAvgMinsTo2kmPOIs': 'Số phút đến các Trường phổ thông trong bán kính 2km',
                              'aliasMinMinsTo2kmPOIs': 'Số phút đến Trường phổ thông gần nhất',
                              'aliasNumPOIsIn2km': 'Số Trường phổ thông trong bán kính 2km',
                              'aliasNumPOIsIn15MinWalk': 'Số Trường phổ thông trong bán kính 15 phút đi bộ'},
               'GTCC': {'hexFeatureGroup': 'Khả năng tiếp cận Trạm GTCC',
                        'poiFeatureGroup': 'Trạm GTCC',
                        'aliasAvgMinsTo2kmPOIs': 'Số phút đến các Trạm GTCC trong bán kính 2km',
                        'aliasMinMinsTo2kmPOIs': 'Số phút đến Trạm GTCC gần nhất',
                        'aliasNumPOIsIn2km': 'Số Trạm GTCC trong bán kính 2km',
                        'aliasNumPOIsIn15MinWalk': 'Số Trạm GTCC trong bán kính 15 phút đi bộ'}
               }

# ======================================================================================================================
def matchHexIdWithPolygon(aHexPolygonCsv, adfHex):
    adfHexPolygons = gpd.read_file(aHexPolygonCsv)
    # converts column 'geometry' in adfHexPolygons which is of type string to a real geometry type
    agdfHexPolygons = gpd.GeoDataFrame(geometry=gpd.GeoSeries.from_wkt(adfHexPolygons['geometry'], crs='4326'),
                                       data=adfHexPolygons)
    #print(agdfHexPolygons.columns)
    #print(agdfHexPolygons.at[0, 'geometry'])

    # notes that values in column 'centroid_coords' of agdfHexPolygons is in (lat, long) format
    # therefore we swap them so that they are in (long, lat) format
    def swapLatLong(aLatLongStr):
        aLatLongStr = aLatLongStr.replace('(','')
        aLatLongStr = aLatLongStr.replace(')', '')
        alatStr = aLatLongStr.split(', ')[0]
        alongStr = aLatLongStr.split(', ')[1]
        aLongLatStr = '(' + alongStr + ', ' + alatStr + ')'
        return aLongLatStr
    agdfHexPolygons['centroid_coords'] = agdfHexPolygons['centroid_coords'].apply(lambda x: swapLatLong(x))
    #print(agdfHexPolygons.at[0, 'centroid_coords'])
    #print(type(agdfHexPolygons.at[0, 'centroid_coords']))

    # assigns hexagon polyline (in column 'geometry' of agdfHexPolygons) to adfHex by matching their centroid_coords
    # the new column 'geometry' in adfHex is of type <class 'shapely.geometry.polygon.Polygon'>
    adfHex = pd.merge(adfHex,agdfHexPolygons[['centroid_coords', 'geometry']], how='left', on='centroid_coords')
    #print(adfHex.columns)
    #print(adfHex.at[0,'geometry'])
    #print(type(adfHex.at[0,'geometry']))
    return adfHex

# ======================================================================================================================
def mkBaseMap():
    latlon = [10.76679, 106.705856]  # [10.77679, 106.705856]
    tiles = 'cartodbpositron'  # or 'Stamen Terrain' or 'Stamen Toner'
    m = Map(location=latlon, tiles=None, zoom_start=11, prefer_canvas=True, control_scale=True,
            zoom_control=True, png_enabled=True)
    TileLayer(tiles=tiles, name='Thành phố Hồ Chí Minh').add_to(m)
    return m

# ======================================================================================================================
def plotHexes2Layer(agdfHex, col2Plot, aColourmap, attribType):

    if attribType == 'avgTimeTo2kmPOIs':
        attribCol = '%s_mins' % col2Plot
        attribDesc = poiCatDescs[col2Plot]['aliasAvgMinsTo2kmPOIs']
    elif attribType == 'minTimeTo2kmPOIs':
        attribCol = '%s_mins' % col2Plot
        attribDesc = poiCatDescs[col2Plot]['aliasMinMinsTo2kmPOIs']
    elif attribType == 'numPOIsIn2km':
        attribCol = col2Plot
        attribDesc = poiCatDescs[col2Plot]['aliasNumPOIsIn2km']
    elif attribType == 'numPOIsIn15MinWalk':
        attribCol = col2Plot
        attribDesc = poiCatDescs[col2Plot]['aliasNumPOIsIn15MinWalk']
    tooltipFields = ['hexId', 'wardDistHex', attribCol]
    tooltipAliases = ['Hex ID', 'Phường', attribDesc]
    tooltip = features.GeoJsonTooltip(fields=tooltipFields, aliases=tooltipAliases,
                                      localize=True, labels=True, sticky=False,
                                      style=""" background-color: #F0EFEF;
                                                border: 2px solid black;
                                                border-radius: 3px;
                                                box-shadow: 3px;""")
    layer = FeatureGroup(name=poiCatDescs[col2Plot]['hexFeatureGroup'], show=False)  # overlay=False
    folium.GeoJson(agdfHex,
                   style_function=lambda x:{'fillColor': aColourmap(x['properties']['%s_scaled' % col2Plot]),
                                            'color': 'gray', 'weight': 1, 'opacity': 0.1, 'dashArray': '5,5',
                                            'fillOpacity': 0.5},
                   tooltip=tooltip).add_to(layer)
    return layer

# ======================================================================================================================
def plotPOIs2Layer(adfPOIs, col2Plot):
    if col2Plot == 'GTCC':
        dfThisPOICat = adfPOIs.loc[adfPOIs['poiType'].isin(['TRAM_XE_BUYT', 'TRAM_XE_BUYT_THUY', 'TRAM_METRO'])]
    elif col2Plot == 'TRUONG_HOC':
        dfThisPOICat = adfPOIs.loc[adfPOIs['poiType'].isin(['TRUONG_TH', 'TRUONG_THCS', 'TRUONG_THPT'])]
    elif col2Plot == 'MAM_NON':
        dfThisPOICat = adfPOIs.loc[adfPOIs['poiType'] == 'TRUONG_MAM_NON']
    else:
        dfThisPOICat = adfPOIs.loc[adfPOIs['poiCat'] == col2Plot]
    dfThisPOICat['wardDist'] = dfThisPOICat['phuongxa'] + ' - ' + dfThisPOICat['thanhphoquanhuyen']
    aPOICatLayer = FeatureGroup(name=poiCatDescs[col2Plot]['poiFeatureGroup'], show=False)
    colourThisPOICat = 'red'
    for idx, row in dfThisPOICat.iterrows():
        aMarkerPOI = CircleMarker(location=[row['lat'], row['long']], radius=6, weight=0, opacity=.3,
                                  color=colourThisPOICat, fillColor=colourThisPOICat, fillOpacity=.4,
                                  tooltip="""<p>%s<br>%s (%s)<br>%s</p>""" %
                                          (row['id2'], row['Title'], row['poiType'], row['wardDist'])). \
            add_to(aPOICatLayer)
    return aPOICatLayer

# ======================================================================================================================
def scale(aVal, gdfHex, col2Plot, attribType, scaleType='minMax'):
    minVal = gdfHex[col2Plot].min()
    maxVal = gdfHex[col2Plot].max()
    if scaleType == 'boxplot':
        [q1, q3] = gdfHex[col2Plot].quantile([.25, .75]).values
        upperBnd = q3 + 1.5 * (q3 - q1)
        lowerBnd = q1 - 1.5 * (q3 - q1)
        maxVal = min(upperBnd, gdfHex[col2Plot].max())
        minVal = max(lowerBnd, gdfHex[col2Plot].min())

    scaledVal = (aVal - minVal) / (maxVal - minVal)
    if attribType == 'avgTimeTo2kmPOIs' or attribType == 'minTimeTo2kmPOIs':  # larger values are worse
        return 1 - scaledVal  # so that the larger the scaled value, the better
    else:
        return scaledVal

def plotHexagons(adfHexWithPolygons, adfAvgAccessAttribHex2PoiCat, adfPOIs, aMapplotFolder, attribType):
    print('adfHexWithPolygons.columns')
    print(adfHexWithPolygons.columns)
    print('\nadfAvgAccessAttribHex2PoiCat.columns')
    print(adfAvgAccessAttribHex2PoiCat.columns)

    adfHexWithPolygons.rename(columns={'hexagon_id': 'hexId'}, inplace=True)
    gdfHex = gpd.GeoDataFrame(pd.merge(adfHexWithPolygons, adfAvgAccessAttribHex2PoiCat, on='hexId', how='left'))
    # not all hex in adfHexWithPolygons exist in adfAvgAccessAttribHex2PoiCat.
    # The missing hexagons are those not having any POIs within their 2km radius, therefore not having any accessibility
    # attributes calculated (look at column "poisWithìn2km" in adfHexWithPolygons, which should be empty)
    # For these missing hexagons, assigns the maximum travel time available (from any hexagon to POI of this type),
    # or 0 (if the accessibility attribute is the number of POIs within 2km or number of POIs within 15-min walk).
    accAttribCols = [acol for acol in adfAvgAccessAttribHex2PoiCat.columns if acol not in ['hexId', 'wardDistHex']]
    if attribType == 'avgTimeTo2kmPOIs' or attribType == 'minTimeTo2kmPOIs':
        for acol in accAttribCols:
            maxThisCol = gdfHex[acol].max()
            gdfHex[acol].fillna(maxThisCol, inplace=True)
            #gdfHex[acol].loc[gdfHex['hexId'].isin(const.hexNot2Plot)] = maxThisCol
    else:
        gdfHex.fillna(0, inplace=True)
        #for acol in accAttribCols:
        #    gdfHex.loc[gdfHex['hexId'].isin(const.hexNot2Plot), acol] = 0
    # print(gdfHex.isna().sum())  # counts the number of missing values in each column
    # recalculates the values of column wardDistHex, so that they are correct for missing hexagons
    gdfHex['wardDistHex'] = gdfHex['ward'] + ' - ' + gdfHex['district']

    # defines a POI category to plot
    cats2Plot = ['01_MUA_SAM', '02_TAI_CHINH', '03_Y_TE', '04_GIAO_DUC', '05_HANH_CHINH', '06_GIAO_THONG',
                 '07_GIAI_TRI', 'MAM_NON', 'TRUONG_HOC', 'GTCC']
    for col2Plot in cats2Plot:
        aBaseMap = mkBaseMap()
        if not os.path.exists('%s/%s' % (aMapplotFolder, attribType)):
            os.makedirs('%s/%s' % (aMapplotFolder, attribType))
        aMapFile = '%s/%s/%s.html' % (aMapplotFolder, attribType, col2Plot)

        # converts the travel time to minutes
        if attribType == 'avgTimeTo2kmPOIs' or attribType == 'minTimeTo2kmPOIs':
            gdfHex['%s_mins' % col2Plot] = gdfHex[col2Plot] / 60

        # scales the values
        gdfHex['%s_scaled' % col2Plot] = gdfHex[col2Plot].apply(lambda x: scale(x, gdfHex, col2Plot,
                                                                                attribType, scaleType='minMax'))
        gdfHex[['hexId', 'wardDistHex', col2Plot, '%s_scaled' % col2Plot]].to_csv('gdfHex.csv', index=False)

        # prepares the colourmap that will be used ot show accessibility to all POI categories
        #colourmap = branca.colormap.linear.YlGnBu_09  # BuGn_09 YlGn_09 Paired_08
        colourmap = branca.colormap.LinearColormap(
            vmin=gdfHex['%s_scaled' % col2Plot].min(),
            vmax=gdfHex['%s_scaled' % col2Plot].max(),
            colors=['white', 'yellow', 'green', 'blue'],  # colors=["red", "orange", "yellow", "green"],
            #caption='Bảng màu chỉ số khả năng tiếp cận POIs của hexagons (càng cao càng tốt).\n'
            #        'Chỉ số này được tính dựa trên số phút đi bộ (trung bình) đến POIs trong bán kính 2km',
        )
        #colourmap.add_to(aBaseMap)

        # plots accessibility of hexagons to this POI category to map
        aHexLayer = plotHexes2Layer(gdfHex, col2Plot, colourmap, attribType)
        aHexLayer.add_to(aBaseMap)

        # plots POIs of this category to map
        # relevant columns in adfPOIs include ['id2', 'phuongxa', 'thanhphoquanhuyen', 'Title', 'poiType',
        # 'poiCat', 'lat', 'long']  'diachi'
        aPOICatLayer = plotPOIs2Layer(adfPOIs, col2Plot)
        aPOICatLayer.add_to(aBaseMap)

        # adds LayerControl
        LayerControl().add_to(aBaseMap)

        # saves the map to file
        aBaseMap.save(aMapFile)
