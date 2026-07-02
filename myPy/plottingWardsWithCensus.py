import os
import pandas as pd

from bokeh.plotting import figure, output_file, output_notebook, show, save
from bokeh.palettes import TolRainbow, Category10
from bokeh.models import ColumnDataSource, HoverTool, BoxAnnotation, Legend, ColorBar, CustomJS, Dropdown
from bokeh.layouts import row, column, gridplot

figWidth = 400
figHeight = 600

poiCatDesc = {'TAT_CA': "Tất cả",
              '01_MUA_SAM': '"Mua sắm"',
              '02_TAI_CHINH': '"Tài chính"',
              '03_Y_TE': '"Y tế"',
              '04_GIAO_DUC': '"Giáo dục"',
              '05_HANH_CHINH': '"Hành chính"',
              '06_GIAO_THONG': '"Giao thông"',
              '07_GIAI_TRI': '"Giải trí"',
              'MAM_NON': '"Mầm non"',
              'TRUONG_HOC': '"Trường học"',
              'GTCC': '"GTCC"'}

def getBounds(aSeries, method):
    '''
    :param aSeries: a pandas series
    :param method: '3Sigma', 'boxplot', or 'hampel'
    :return: [upperBound, lowerBound] of normal values in aSeries
    '''
    if method=='3Sigma':
        upperBnd = aSeries.mean() + 3 * aSeries.std()
        lowerBnd = aSeries.mean() - 3 * aSeries.std()
    elif method=='boxplot':
        [q1, q3] = aSeries.quantile([.25, .75]).values
        upperBnd = q3 + 1.5 * (q3 - q1)
        lowerBnd = q1 - 1.5 * (q3 - q1)
    elif method=='hampel':
        bSeries = abs(aSeries - aSeries.median())
        madm = 1.4826 * bSeries.median()
        upperBnd = aSeries.median() + 3 * madm
        lowerBnd = aSeries.median() - 3 * madm
    else:
        print('Method %s not recognised. Valid methods are 3Sigma, boxplot, or hampel')
        return None
    # idxOutliers = aSeries[(aSeries>upperBnd) | (aSeries<lowerBnd)].index
    # print('3-Sigma, upperBnd %.3f, lowerBnd %.3f' % (upperBnd,lowerBnd))
    # print(aSeries[idxOutliers])
    return [upperBnd, lowerBnd]

def mkScatterPlots_avgTimeTo2kmPOIs(adfSub, aCat2Plot):
    adfSub['walkTimeMins'] = adfSub['walkTimeSecs'].apply(lambda x: x / 60)
    [uBound, lBound] = getBounds(adfSub['walkTimeMins'], 'boxplot')
    [q1, q2, q3] = adfSub['walkTimeMins'].quantile([.25, .5, .75]).values

    # initiates 1st scatterplot --------------------------------------------------------------------------------
    p1 = figure(title='Thời gian đi bộ trung bình đến các POI %s\ntrong bán kính 2km '
                      'theo tổng dân số phường/xã' % poiCatDesc[aCat2Plot])
    # adds the box annotations for quartiles and outliers
    p1.add_layout(BoxAnnotation(bottom=uBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='red'))
    p1.add_layout(BoxAnnotation(bottom=q2, top=q3, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    p1.add_layout(BoxAnnotation(bottom=q1, top=q2, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    if lBound > 0:
        p1.add_layout(BoxAnnotation(top=lBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                    line_dash='dashed', line_width=1, line_alpha=.7, line_color='green'))
    # adds the scatter plot
    p1LargeVals = p1.scatter(x='totalByThousand', y='walkTimeMins',
                             source=ColumnDataSource(adfSub.loc[adfSub['walkTimeMins'] >= uBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='red')
    p1NormalVals = p1.scatter(x='totalByThousand', y='walkTimeMins',
                              source=ColumnDataSource(adfSub.loc[(adfSub['walkTimeMins'] < uBound) &
                                                                 (adfSub['walkTimeMins'] > lBound)]),
                              marker='circle', size=10, line_color=None, hover_alpha=1,
                              fill_alpha=.5, fill_color='blue')
    p1SmallVals = p1.scatter(x='totalByThousand', y='walkTimeMins',
                             source=ColumnDataSource(adfSub.loc[adfSub['walkTimeMins'] <= lBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='green')
    # adds HoverTool
    p1.add_tools(HoverTool(renderers=[p1LargeVals, p1NormalVals, p1SmallVals], attachment='right',
                           tooltips=[('Phường', '@wardDistHex'),
                                     ('Tổng dân số (người)', '@total'),
                                     ('Số phút đi bộ', '@walkTimeMins')]))
    # sets axes' label
    p1.xaxis.axis_label = 'Tổng dân số phường/xã (ngàn người)'
    p1.yaxis.axis_label = 'Số phút đi bộ'

    # initiates 2nd scatter plot -------------------------------------------------------------------------------
    p2 = figure(title='Thời gian đi bộ trung bình đến các POI %s\ntrong bán kính 2km '
                      'theo mật độ dân số phường/xã' % poiCatDesc[aCat2Plot])
    # adds the box annotations for quartiles and outliers
    p2.add_layout(BoxAnnotation(bottom=uBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='red'))
    p2.add_layout(BoxAnnotation(bottom=q2, top=q3, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    p2.add_layout(BoxAnnotation(bottom=q1, top=q2, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    if lBound > 0:
        p2.add_layout(BoxAnnotation(top=lBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                    line_dash='dashed', line_width=1, line_alpha=.7, line_color='green'))
    # adds the scatter plot ------------------------------------------------------------------------------------
    p2LargeVals = p2.scatter(x='popDensity', y='walkTimeMins',
                             source=ColumnDataSource(adfSub.loc[adfSub['walkTimeMins'] >= uBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='red')
    p2NormalVals = p2.scatter(x='popDensity', y='walkTimeMins',
                              source=ColumnDataSource(adfSub.loc[(adfSub['walkTimeMins'] < uBound) &
                                                                 (adfSub['walkTimeMins'] > lBound)]),
                              marker='circle', size=10, line_color=None, hover_alpha=1,
                              fill_alpha=.5, fill_color='blue')
    p2SmallVals = p2.scatter(x='popDensity', y='walkTimeMins',
                             source=ColumnDataSource(adfSub.loc[adfSub['walkTimeMins'] <= lBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='green')
    # adds HoverTool
    p2.add_tools(HoverTool(renderers=[p2LargeVals, p2NormalVals, p2SmallVals], attachment='left',
                           tooltips=[('Phường', '@wardDistHex'),
                                     ('Mật độ dân số (ngàn người/km2)', '@popDensity'),
                                     ('Số phút đi bộ', '@walkTimeMins')]))
    # sets axes' label
    p2.xaxis.axis_label = 'Mật độ dân số phường/xã (ngàn người/km2)'
    p2.yaxis.axis_label = 'Số phút đi bộ'

    return p1, p2

def mkScatterPlots_minTimeTo2kmPOIs(adfSub, aCat2Plot):
    adfSub['walkTimeMins'] = adfSub['walkTimeSecs'].apply(lambda x: x / 60)
    [uBound, lBound] = getBounds(adfSub['walkTimeMins'], 'boxplot')
    [q1, q2, q3] = adfSub['walkTimeMins'].quantile([.25, .5, .75]).values

    # initiates 1st scatterplot --------------------------------------------------------------------------------
    p1 = figure(title='Thời gian đi bộ đến POI %s gần nhất\ntheo tổng dân số phường/xã' % poiCatDesc[aCat2Plot])
    # adds the box annotations for quartiles and outliers
    p1.add_layout(BoxAnnotation(bottom=uBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='red'))
    p1.add_layout(BoxAnnotation(bottom=q2, top=q3, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    p1.add_layout(BoxAnnotation(bottom=q1, top=q2, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    if lBound > 0:
        p1.add_layout(BoxAnnotation(top=lBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                    line_dash='dashed', line_width=1, line_alpha=.7, line_color='green'))
    # adds the scatter plot
    p1LargeVals = p1.scatter(x='totalByThousand', y='walkTimeMins',
                             source=ColumnDataSource(adfSub.loc[adfSub['walkTimeMins'] >= uBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='red')
    p1NormalVals = p1.scatter(x='totalByThousand', y='walkTimeMins',
                              source=ColumnDataSource(adfSub.loc[(adfSub['walkTimeMins'] < uBound) &
                                                                 (adfSub['walkTimeMins'] > lBound)]),
                              marker='circle', size=10, line_color=None, hover_alpha=1,
                              fill_alpha=.5, fill_color='blue')
    p1SmallVals = p1.scatter(x='totalByThousand', y='walkTimeMins',
                             source=ColumnDataSource(adfSub.loc[adfSub['walkTimeMins'] <= lBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='green')
    # adds HoverTool
    p1.add_tools(HoverTool(renderers=[p1LargeVals, p1NormalVals, p1SmallVals], attachment='right',
                           tooltips=[('Phường', '@wardDistHex'),
                                     ('Tổng dân số (người)', '@total'),
                                     ('Số phút đi bộ', '@walkTimeMins')]))
    # sets axes' label
    p1.xaxis.axis_label = 'Tổng dân số phường/xã (ngàn người)'
    p1.yaxis.axis_label = 'Số phút đi bộ'

    # initiates 2nd scatter plot -------------------------------------------------------------------------------
    p2 = figure(title='Thời gian đi bộ đến POI %s gần nhất\ntheo mật độ dân số phường/xã' %
                      poiCatDesc[aCat2Plot])
    # adds the box annotations for quartiles and outliers
    p2.add_layout(BoxAnnotation(bottom=uBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='red'))
    p2.add_layout(BoxAnnotation(bottom=q2, top=q3, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    p2.add_layout(BoxAnnotation(bottom=q1, top=q2, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    if lBound > 0:
        p2.add_layout(BoxAnnotation(top=lBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                    line_dash='dashed', line_width=1, line_alpha=.7, line_color='green'))
    # adds the scatter plot ------------------------------------------------------------------------------------
    p2LargeVals = p2.scatter(x='popDensity', y='walkTimeMins',
                             source=ColumnDataSource(adfSub.loc[adfSub['walkTimeMins'] >= uBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='red')
    p2NormalVals = p2.scatter(x='popDensity', y='walkTimeMins',
                              source=ColumnDataSource(adfSub.loc[(adfSub['walkTimeMins'] < uBound) &
                                                                 (adfSub['walkTimeMins'] > lBound)]),
                              marker='circle', size=10, line_color=None, hover_alpha=1,
                              fill_alpha=.5, fill_color='blue')
    p2SmallVals = p2.scatter(x='popDensity', y='walkTimeMins',
                             source=ColumnDataSource(adfSub.loc[adfSub['walkTimeMins'] <= lBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='green')
    # adds HoverTool
    p2.add_tools(HoverTool(renderers=[p2LargeVals, p2NormalVals, p2SmallVals], attachment='left',
                           tooltips=[('Phường', '@wardDistHex'),
                                     ('Mật độ dân số (ngàn người/km2)', '@popDensity'),
                                     ('Số phút đi bộ', '@walkTimeMins')]))
    # sets axes' label
    p2.xaxis.axis_label = 'Mật độ dân số phường/xã (ngàn người/km2)'
    p2.yaxis.axis_label = 'Số phút đi bộ'

    return p1, p2

def mkScatterPlots_numPOIsIn2km(adfSub, aCat2Plot):
    [uBound, lBound] = getBounds(adfSub['nPOIs'], 'boxplot')
    [q1, q2, q3] = adfSub['nPOIs'].quantile([.25, .5, .75]).values

    # initiates 1st scatterplot --------------------------------------------------------------------------------
    p1 = figure(title='Số POI %s trung bình trong bán kính 2km\ntheo tổng dân số phường/xã' %
                      poiCatDesc[aCat2Plot])
    # adds the box annotations for quartiles and outliers
    p1.add_layout(BoxAnnotation(bottom=uBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='green'))
    p1.add_layout(BoxAnnotation(bottom=q2, top=q3, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    p1.add_layout(BoxAnnotation(bottom=q1, top=q2, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    if lBound > 0:
        p1.add_layout(BoxAnnotation(top=lBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                    line_dash='dashed', line_width=1, line_alpha=.7, line_color='red'))
    # adds the scatter plot
    p1LargeVals = p1.scatter(x='totalByThousand', y='nPOIs',
                             source=ColumnDataSource(adfSub.loc[adfSub['nPOIs'] >= uBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='green')
    p1NormalVals = p1.scatter(x='totalByThousand', y='nPOIs',
                              source=ColumnDataSource(adfSub.loc[(adfSub['nPOIs'] < uBound) &
                                                                 (adfSub['nPOIs'] > lBound)]),
                              marker='circle', size=10, line_color=None, hover_alpha=1,
                              fill_alpha=.5, fill_color='blue')
    p1SmallVals = p1.scatter(x='totalByThousand', y='nPOIs',
                             source=ColumnDataSource(adfSub.loc[adfSub['nPOIs'] <= lBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='red')
    # addHoverTool
    p1.add_tools(HoverTool(renderers=[p1LargeVals, p1NormalVals, p1SmallVals], attachment='right',
                           tooltips=[('Phường', '@wardDistHex'),
                                     ('Tổng dân số (người)', '@total'),
                                     ('Số POI', '@nPOIs')]))
    # sets axes' label
    p1.xaxis.axis_label = 'Tổng dân số phường/xã (ngàn người)'
    p1.yaxis.axis_label = 'Số POIs trong bán kính 2 km'

    # initiates 2nd scatter plot -------------------------------------------------------------------------------
    p2 = figure(title='Số POI %s trung bình trong bán kính 2km\ntheo mật độ dân số phường/xã' %
                      poiCatDesc[aCat2Plot])
    # adds the box annotations for quartiles and outliers
    p2.add_layout(BoxAnnotation(bottom=uBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='green'))
    p2.add_layout(BoxAnnotation(bottom=q2, top=q3, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    p2.add_layout(BoxAnnotation(bottom=q1, top=q2, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    if lBound > 0:
        p2.add_layout(BoxAnnotation(top=lBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                    line_dash='dashed', line_width=1, line_alpha=.7, line_color='red'))
    # adds the scatter plot ------------------------------------------------------------------------------------
    p2LargeVals = p2.scatter(x='popDensity', y='nPOIs',
                             source=ColumnDataSource(adfSub.loc[adfSub['nPOIs'] >= uBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='green')
    p2NormalVals = p2.scatter(x='popDensity', y='nPOIs',
                              source=ColumnDataSource(adfSub.loc[(adfSub['nPOIs'] < uBound) &
                                                                 (adfSub['nPOIs'] > lBound)]),
                              marker='circle', size=10, line_color=None, hover_alpha=1,
                              fill_alpha=.5, fill_color='blue')
    p2SmallVals = p2.scatter(x='popDensity', y='nPOIs',
                             source=ColumnDataSource(adfSub.loc[adfSub['nPOIs'] <= lBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='red')
    # adds HoverTool
    p2.add_tools(HoverTool(renderers=[p2LargeVals, p2NormalVals, p2SmallVals], attachment='left',
                           tooltips=[('Phường', '@wardDistHex'),
                                     ('Mật độ dân số (ngàn người/km2)', '@popDensity'),
                                     ('Số POI', '@nPOIs')]))
    # sets axes' label
    p2.xaxis.axis_label = 'Mật độ dân số phường/xã (ngàn người/km2)'
    p2.yaxis.axis_label = 'Số POIs trong bán kính 2 km'

    return p1, p2

def mkScatterPlots_numPOIsIn15MinWalk(adfSub, aCat2Plot):
    [uBound, lBound] = getBounds(adfSub['nPOIs'], 'boxplot')
    [q1, q2, q3] = adfSub['nPOIs'].quantile([.25, .5, .75]).values

    # initiates 1st scatterplot --------------------------------------------------------------------------------
    p1 = figure(title='Số POI %s trung bình trong bán kính 15 phút\nđi bộ theo tổng dân số phường/xã' %
                      poiCatDesc[aCat2Plot])
    # adds the box annotations for quartiles and outliers
    p1.add_layout(BoxAnnotation(bottom=uBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='green'))
    p1.add_layout(BoxAnnotation(bottom=q2, top=q3, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    p1.add_layout(BoxAnnotation(bottom=q1, top=q2, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    if lBound > 0:
        p1.add_layout(BoxAnnotation(top=lBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                    line_dash='dashed', line_width=1, line_alpha=.7, line_color='red'))
    # adds the scatter plot
    p1LargeVals = p1.scatter(x='totalByThousand', y='nPOIs',
                             source=ColumnDataSource(adfSub.loc[adfSub['nPOIs'] >= uBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='green')
    p1NormalVals = p1.scatter(x='totalByThousand', y='nPOIs',
                              source=ColumnDataSource(adfSub.loc[(adfSub['nPOIs'] < uBound) &
                                                                 (adfSub['nPOIs'] > lBound)]),
                              marker='circle', size=10, line_color=None, hover_alpha=1,
                              fill_alpha=.5, fill_color='blue')
    p1SmallVals = p1.scatter(x='totalByThousand', y='nPOIs',
                             source=ColumnDataSource(adfSub.loc[adfSub['nPOIs'] <= lBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='red')
    # add HoverTool
    p1.add_tools(HoverTool(renderers=[p1LargeVals, p1NormalVals, p1SmallVals], attachment='right',
                           tooltips=[('Phường', '@wardDistHex'),
                                     ('Tổng dân số (người)', '@total'),
                                     ('Số POI', '@nPOIs')]))
    # sets axes' label
    p1.xaxis.axis_label = 'Tổng dân số phường/xã (ngàn người)'
    p1.yaxis.axis_label = 'Số POIs trong bán kính 15 phút đi bộ'

    # initiates 2nd scatter plot -------------------------------------------------------------------------------
    p2 = figure(title='Số POI %s trung bình trong bán kính 15 phút\nđi bộ theo mật độ dân số phường/xã' %
                      poiCatDesc[aCat2Plot])
    # adds the box annotations for quartiles and outliers
    p2.add_layout(BoxAnnotation(bottom=uBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='green'))
    p2.add_layout(BoxAnnotation(bottom=q2, top=q3, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    p2.add_layout(BoxAnnotation(bottom=q1, top=q2, fill_alpha=0, level='underlay', propagate_hover=True,
                                line_dash='dashed', line_width=1, line_alpha=.7, line_color='blue'))
    if lBound > 0:
        p2.add_layout(BoxAnnotation(top=lBound, fill_alpha=0, level='underlay', propagate_hover=True,
                                    line_dash='dashed', line_width=1, line_alpha=.7, line_color='red'))
    # adds the scatter plot ------------------------------------------------------------------------------------
    p2LargeVals = p2.scatter(x='popDensity', y='nPOIs',
                             source=ColumnDataSource(adfSub.loc[adfSub['nPOIs'] >= uBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='green')
    p2NormalVals = p2.scatter(x='popDensity', y='nPOIs',
                              source=ColumnDataSource(adfSub.loc[(adfSub['nPOIs'] < uBound) &
                                                                 (adfSub['nPOIs'] > lBound)]),
                              marker='circle', size=10, line_color=None, hover_alpha=1,
                              fill_alpha=.5, fill_color='blue')
    p2SmallVals = p2.scatter(x='popDensity', y='nPOIs',
                             source=ColumnDataSource(adfSub.loc[adfSub['nPOIs'] <= lBound]),
                             marker='circle', size=10, line_color=None, hover_alpha=1,
                             fill_alpha=.5, fill_color='red')
    # adds HoverTool
    p2.add_tools(HoverTool(renderers=[p2LargeVals, p2NormalVals, p2SmallVals], attachment='left',
                           tooltips=[('Phường', '@wardDistHex'),
                                     ('Mật độ dân số (ngàn người/km2)', '@popDensity'),
                                     ('Số POI', '@nPOIs')]))
    # sets axes' label
    p2.xaxis.axis_label = 'Mật độ dân số phường/xã (ngàn người/km2)'
    p2.yaxis.axis_label = 'Số POIs trong bán kính 15 phút đi bộ'

    return p1, p2

# ======================================================================================================================
def mkScatterPlots(adfAvgAccessWard2PoiCat, aPlotFolder, attribType):
    #print(adfAvgAccessWard2PoiCat.columns)

    if not os.path.exists('%s/%s' % (aPlotFolder, attribType)):
        os.makedirs('%s/%s' % (aPlotFolder, attribType))

    # reshapes adfAvgAccessWard2PoiCat
    adfAvgAccessWard2PoiCat_2 = pd.DataFrame()
    for aCat in ['TAT_CA', '01_MUA_SAM', '02_TAI_CHINH', '03_Y_TE', '04_GIAO_DUC', '05_HANH_CHINH', '06_GIAO_THONG',
                 '07_GIAI_TRI', 'MAM_NON', 'TRUONG_HOC', 'GTCC']:
        cols = ['wardDistHex', 'wardDistCensus', 'total', 'u4', '5_19', 'o65', 'areaM2', aCat]
        adfSub = adfAvgAccessWard2PoiCat[cols]
        if attribType == 'avgTimeTo2kmPOIs' or attribType == 'minTimeTo2kmPOIs':
            adfSub.rename(columns={aCat: 'walkTimeSecs'}, inplace=True)
        else:
            adfSub.rename(columns={aCat: 'nPOIs'}, inplace=True)
        adfSub['poiCat'] = aCat
        adfAvgAccessWard2PoiCat_2 = pd.concat([adfAvgAccessWard2PoiCat_2, adfSub])
    adfAvgAccessWard2PoiCat_2.reset_index(inplace=True, drop=True)

    for aCat2Plot in ['01_MUA_SAM', '02_TAI_CHINH', '03_Y_TE', '04_GIAO_DUC', '05_HANH_CHINH',
                      '06_GIAO_THONG', '07_GIAI_TRI', 'MAM_NON', 'TRUONG_HOC', 'GTCC']:
        adfSub = adfAvgAccessWard2PoiCat_2.loc[adfAvgAccessWard2PoiCat_2['poiCat'] == aCat2Plot]
        adfSub['totalByThousand'] = adfSub['total'] / 1e3
        adfSub['areaKm2'] = adfSub['areaM2'] / 1e6
        adfSub['popDensity'] = adfSub['totalByThousand'] / adfSub['areaKm2']

        if attribType == 'avgTimeTo2kmPOIs':
            p1,p2 = mkScatterPlots_avgTimeTo2kmPOIs(adfSub, aCat2Plot)

        elif attribType == 'minTimeTo2kmPOIs':
            p1,p2 = mkScatterPlots_minTimeTo2kmPOIs(adfSub, aCat2Plot)

        elif attribType == 'numPOIsIn2km':
            p1,p2 = mkScatterPlots_numPOIsIn2km(adfSub, aCat2Plot)

        else:  # attribType == 'numPOIsIn15MinWalk'
            p1,p2 = mkScatterPlots_numPOIsIn15MinWalk(adfSub, aCat2Plot)

        grid = gridplot([[p1, p2]], width=figWidth, height=figHeight)
        output_file('%s/%s/%s.html' % (aPlotFolder, attribType, aCat2Plot))
        save(grid)

    # for each aCat2Plot in  makes scatter plots of
    # (1) aCat2Plot vs total population and
    # (2) aCat2Plot vs population density

    # makes scatter plots of
    # (1) 03_Y_TE vs total population,
    # (2) 03_Y_TE vs population density,
    # (4) 03_Y_TE vs number of people O65
    # (4) 03_Y_TE vs proportion of people O65 over the total population

    # makes scatter plots of
    # (1) MAM_NON vs total population,
    # (2) MAM_NON vs population density,
    # (3) MAM_NON vs number of children U5
    # (4) MAM_NON vs proportion of number of children U5 over the total population

