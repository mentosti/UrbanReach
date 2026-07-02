import os
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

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
              'GTCC': '"Giao thông công cộng"'}

# ======================================================================================================================
def mkBoxplotAccessAtribByWard(adfAvgAccessHex2PoiCat, adfAvgAccessWard2PoiCat, nWardsEachEnd, aPlotFolder, attribType):
    if not os.path.exists('%s/%s' % (aPlotFolder, attribType)):
        os.makedirs('%s/%s' % (aPlotFolder, attribType))

    for aCat2Plot in ['01_MUA_SAM', '02_TAI_CHINH', '03_Y_TE', '04_GIAO_DUC', '05_HANH_CHINH', '06_GIAO_THONG',
                      '07_GIAI_TRI', 'MAM_NON', 'TRUONG_HOC', 'GTCC']:
        aFile = '%s/%s/%s.png' % (aPlotFolder, attribType, aCat2Plot)

        # finds the list of 20 wards with shortest average travel time to a given category
        adfAvgAccessWard2PoiCat.sort_values(by=[aCat2Plot], ascending=False, inplace=True)
        if attribType == 'avgTimeTo2kmPOIs' or attribType == 'minTimeTo2kmPOIs':
            adfAvgAccessWard2PoiCat.sort_values(by=[aCat2Plot], ascending=True, inplace=True)
            # converts travel times in column aCat2Plot into minutes
            adfAvgAccessWard2PoiCat[aCat2Plot] = adfAvgAccessWard2PoiCat[aCat2Plot] / 60
        wardsShortestTravTime = adfAvgAccessWard2PoiCat['wardDistHex'].head(nWardsEachEnd).tolist()
        wardsLongestTravTime = adfAvgAccessWard2PoiCat['wardDistHex'].tail(nWardsEachEnd).tolist()
        #print(wardsShortestTravTime)
        #print(wardsLongestTravTime)

        # initiates the plots
        f, axs = plt.subplots(1, 2, figsize=(12, 8))

        # plots the top 20
        ax1 = axs[0]
        ax1.clear()
        # gets the data corresponding to the top nWardsEachEnd wards
        dfHex2PoiCatSub = adfAvgAccessHex2PoiCat.loc[adfAvgAccessHex2PoiCat['wardDistHex'].isin(wardsShortestTravTime)]
        sns.boxplot(data=dfHex2PoiCatSub, x=aCat2Plot, y='wardDistHex', ax=ax1,
                    fill=False, color="0", linewidth=.75, width=.5, native_scale=True, showmeans=True,
                    flierprops={'marker': 'x', 'markersize': 3}, order=wardsShortestTravTime,
                    # boxprops={"facecolor": (.3, .5, .7, .5)},
                    # medianprops={"color": "k", "linewidth": 1}
                    )
        # formats the plot
        if attribType == 'avgTimeTo2kmPOIs':
            # plots a vertical line marking the 15 minute threshold
            ax1.axvline(900 / 60, color="r", dashes=(2, 2))
            ax1.set_title('%d phường/xã có thời gian đi bộ ngắn nhất\n đến các POIs %s trong phạm vi 2km' %
                          (nWardsEachEnd, poiCatDesc[aCat2Plot]), fontsize=10, fontweight='bold', loc='right')
            if aCat2Plot == 'TAT_CA':
                ax1.set_title('%d phường/xã có thời gian đi bộ ngắn nhất\n đến tất cả POIs trong phạm vi 2km' %
                              nWardsEachEnd, fontsize=10, fontweight='bold', loc='right')
            ax1.set_xlabel(xlabel='Thời gian đi bộ trung bình (phút)', fontsize=10)

        elif attribType == 'minTimeTo2kmPOIs':
            # plots a vertical line marking the 15 minute threshold
            ax1.axvline(900 / 60, color="r", dashes=(2, 2))
            ax1.set_title('%d phường/xã có thời gian đi bộ ngắn nhất\n đến 1 POI %s bất kỳ' %
                          (nWardsEachEnd, poiCatDesc[aCat2Plot]), fontsize=10, fontweight='bold', loc='right')
            if aCat2Plot == 'TAT_CA':
                ax1.set_title('%d phường/xã có thời gian đi bộ ngắn nhất\n đến 1 POI bất kỳ' %
                              nWardsEachEnd, fontsize=10, fontweight='bold', loc='right')
            ax1.set_xlabel(xlabel='Thời gian đi bộ trung bình (phút)', fontsize=10)

        elif attribType == 'numPOIsIn2km':
            ax1.set_title('%d phường/xã có nhiều POIs %s nhất\n trong phạm vi 2 km' %
                          (nWardsEachEnd, poiCatDesc[aCat2Plot]), fontsize=10, fontweight='bold', loc='right')
            if aCat2Plot == 'TAT_CA':
                ax1.set_title('%d phường/xã có nhiều POIs nhất\n trong phạm vi 2 km' %
                              nWardsEachEnd, fontsize=10, fontweight='bold', loc='right')
            ax1.set_xlabel(xlabel='Số POIs', fontsize=10)

        else:  # attribType == 'numPOIsIn15MinWalk':
            ax1.set_title('%d phường/xã có nhiều POIs %s nhất\n trong phạm vi 15 phút đi bộ' %
                          (nWardsEachEnd, poiCatDesc[aCat2Plot]), fontsize=10, fontweight='bold', loc='right')
            if aCat2Plot == 'TAT_CA':
                ax1.set_title('%d phường/xã có nhiều POIs nhất\n trong phạm vi 15 phút đi bộ' %
                              nWardsEachEnd, fontsize=10, fontweight='bold', loc='right')
            ax1.set_xlabel(xlabel='Số POIs', fontsize=10)

        ax1.set(ylabel=None)
        ax1.set_xticklabels(ax1.get_xticklabels(), size=10)
        ax1.set_yticklabels(ax1.get_yticklabels(), size=10)
        ax1.xaxis.grid(True)

        # plots the bottom 20
        ax2 = axs[1]
        ax2.clear()
        # gets the data corresponding to the bottom 20 wards
        dfHex2PoiCatSub = adfAvgAccessHex2PoiCat.loc[adfAvgAccessHex2PoiCat['wardDistHex'].isin(wardsLongestTravTime)]
        sns.boxplot(data=dfHex2PoiCatSub, x=aCat2Plot, y='wardDistHex', ax=ax2,
                    fill=False, color="0", linewidth=.75, width=.5, native_scale=True, showmeans=True,
                    flierprops={'marker': 'x', 'markersize': 3}, order=wardsLongestTravTime,
                    # boxprops={"facecolor": (.3, .5, .7, .5)},
                    # medianprops={"color": "k", "linewidth": 1}
                    )

        # formats the plot
        if attribType == 'avgTimeTo2kmPOIs':
            # plots a vertical line marking the 15 minute threshold
            ax2.axvline(900 / 60, color="r", dashes=(2, 2))
            ax2.set_title('%d phường/xã có thời gian đi bộ lâu nhất\n đến các POIs %s trong phạm vi 2km' %
                          (nWardsEachEnd, poiCatDesc[aCat2Plot]), fontsize=10, fontweight='bold', loc='right')
            if aCat2Plot == 'TAT_CA':
                ax2.set_title('%d phường/xã có thời gian đi bộ lâu nhất\n đến tất cả POIs trong phạm vi 2km' %
                              nWardsEachEnd, fontsize=10, fontweight='bold', loc='right')
            ax2.set_xlabel(xlabel='Thời gian đi bộ trung bình (phút)', fontsize=10)

        elif attribType == 'minTimeTo2kmPOIs':
            # plots a vertical line marking the 15 minute threshold
            ax2.axvline(900 / 60, color="r", dashes=(2, 2))
            ax2.set_title('%d phường/xã có thời gian đi bộ lâu nhất\n đến 1 POI %s bất kỳ' %
                          (nWardsEachEnd, poiCatDesc[aCat2Plot]), fontsize=10, fontweight='bold', loc='right')
            if aCat2Plot == 'TAT_CA':
                ax2.set_title('%d phường/xã có thời gian đi bộ lâu nhất\n đến 1 POI bất kỳ' %
                              nWardsEachEnd, fontsize=10, fontweight='bold', loc='right')
            ax2.set_xlabel(xlabel='Thời gian đi bộ trung bình (phút)', fontsize=10)

        elif attribType == 'numPOIsIn2km':
            ax2.set_title('%d phường/xã có ít POIs %s nhất\n trong phạm vi 2 km' %
                          (nWardsEachEnd, poiCatDesc[aCat2Plot]), fontsize=10, fontweight='bold', loc='right')
            if aCat2Plot == 'TAT_CA':
                ax2.set_title('%d phường/xã có ít POIs nhất\n trong phạm vi 2 km' % nWardsEachEnd,
                              fontsize=10, fontweight='bold', loc='right')
            ax2.set_xlabel(xlabel='Số POIs', fontsize=10)

        else:  # attribType == 'numPOIsIn15MinWalk':
            ax2.set_title('%d phường/xã có ít POIs %s nhất\n trong phạm vi 15 phút đi bộ' %
                          (nWardsEachEnd, poiCatDesc[aCat2Plot]), fontsize=10, fontweight='bold', loc='right')
            if aCat2Plot == 'TAT_CA':
                ax2.set_title('%d phường/xã có nhiều POIs nhất\n trong phạm vi 15 phút đi bộ' %
                              nWardsEachEnd, fontsize=10, fontweight='bold', loc='right')
            ax2.set_xlabel(xlabel='Số POIs', fontsize=10)

        # ax2.set(xlim=(-10, 150))
        ax2.set(ylabel=None)
        ax2.set_xticklabels(ax2.get_xticklabels(), size=10)
        ax2.set_yticklabels(ax2.get_yticklabels(), size=10)

        plt.tight_layout()
        f.savefig(aFile)
