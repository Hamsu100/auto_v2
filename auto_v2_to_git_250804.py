from pandas.core.indexes.base import Index
import pyupbit
import numpy as np
import pandas as pd
from scipy import stats
import time
import datetime
import psycopg2




access = ""
secret = ""
upbit = pyupbit.Upbit(access, secret)


# 조작변수

# Today Market
# Every 10 % Down Ratio
constArrByMarket = [
    {
        'search_day_criteria': 2,
        're_buy_count': 2,
        'max_ratio': 1.005,
        'earn_ratio': 7,
        're_buy_ratio': 1 - 0.98,
        'today_down_ratio': 1
    },
    {
        'search_day_criteria': 2,
        're_buy_count': 2,
        'max_ratio': 1.005,
        'earn_ratio': 6,
        're_buy_ratio': 1 - 0.97,
        'today_down_ratio': 1
    },
    {
        'search_day_criteria': 3,
        're_buy_count': 3,
        'max_ratio': 1.005,
        'earn_ratio': 6,
        're_buy_ratio': 1 - 0.97,
        'today_down_ratio': 1
    },
    {
        'search_day_criteria': 3,
        're_buy_count': 3,
        'max_ratio': 1.005,
        'earn_ratio': 5,
        're_buy_ratio': 1 - 0.97,
        'today_down_ratio': 2
    },
    {
        'search_day_criteria': 3,
        're_buy_count': 4,
        'max_ratio': 1.005,
        'earn_ratio': 5,
        're_buy_ratio': 1 - 0.97,
        'today_down_ratio': 2
    },
    {
        'search_day_criteria': 3,
        're_buy_count': 4,
        'max_ratio': 1.005,
        'earn_ratio': 5,
        're_buy_ratio': 1 - 0.96,
        'today_down_ratio': 2
    },
    {
        'search_day_criteria': 3,
        're_buy_count': 5,
        'max_ratio': 1.005,
        'earn_ratio': 4,
        're_buy_ratio': 1 - 0.96,
        'today_down_ratio': 3
    },
    {
        'search_day_criteria': 4,
        're_buy_count': 5,
        'max_ratio': 1.005,
        'earn_ratio': 3,
        're_buy_ratio': 1 - 0.96,
        'today_down_ratio': 3
    },
    {
        'search_day_criteria': 4,
        're_buy_count': 6,
        'max_ratio': 1.005,
        'earn_ratio': 3,
        're_buy_ratio': 1 - 0.96,
        'today_down_ratio': 3
    },
    {
        'search_day_criteria': 4,
        're_buy_count': 6,
        'max_ratio': 1.005,
        'earn_ratio': 2,
        're_buy_ratio': 1 - 0.95,
        'today_down_ratio': 4
    }
]

constDict = constArrByMarket[5]

currentMarketDown = []
currentMarketUp = []

# Global 변수
walletInfo = []
walletInfoInDict = {}

# 코인 정보 가져오기
def getTicker():
    return pyupbit.get_tickers(fiat="KRW")

def getCurrentPrice(cc):
    return pyupbit.get_current_price(cc)

def getCoinInfo(cc):
    return pyupbit.get_ohlcv(cc, count=constDict['search_day_criteria'], interval="day")

def buyValid(cc):
    buyFlag = False

    cc_df = getCoinInfo(cc)
    if cc_df is None:
        print(f'THIS COIN HAS NO DATAS')
        return buyFlag
    if len(cc_df) < constDict['search_day_criteria']:
        print(f'This Coin is New')
        return buyFlag
    
    cc_df_new = cc_df.sort_values(by="low", ascending=False)

     
    if cc_df_new.equals(cc_df):
        checkWallet = checkCurrent(cc)
        curDownRatio = (1 - cc_df.iloc[-1]['close'] / cc_df.iloc[-1]['open']) * 100
        if curDownRatio <= constDict['today_down_ratio']:
            print(f'Today Down: {curDownRatio}, Config: {constDict['today_down_ratio']}')
            return False
        if checkWallet is not None:
            if checkWallet > constDict['re_buy_ratio']:
                cPrice = getCurrentPrice(cc)
                maxLimit = cc_df.iloc[-1]['low'] * constDict['max_ratio']
                log(cc_df.iloc[-1]['low'], cPrice)
                if cPrice < maxLimit:
                    buyFlag = True
                else:
                    print(f'현재 가격 > 전날 저가 * {constDict['max_ratio']}, {cPrice} > {maxLimit}')
            else:
                print(f'하락률이 재구매 하락률보다 낮음. {checkWallet} < {constDict['re_buy_ratio']}')
        else:
            cur = getCurrentPrice(cc)
            maxLim = cc_df.iloc[-1]['low'] * constDict['max_ratio']
            log(cc_df.iloc[-1]['low'], cur)
            if cur < maxLim:
                buyFlag = True
            else:
                print(f'현재 가격 > 전날 저가 * {constDict['max_ratio']}, {cur} > {maxLim}')
    else:
        print(f'{constDict['search_day_criteria']}일 연속 저가 아님.')
    return buyFlag

def checkCurrent(cc):
    global walletInfoInDict
    validWallet = walletInfoInDict.get(cc)
    if validWallet is not None:
        avgPrice = float(validWallet['avg_buy_price'])
        currentPrice = float(getCurrentPrice(cc))
        validWallet = 1 - (currentPrice / avgPrice)
        log(cc, "avg price: " + str(avgPrice) + ', current price: '+ str(currentPrice) + ', c/a ratio: ' + str(validWallet))
    return validWallet

def getCurrentAvgPrice2(cc):
    global walletInfoInDict
    updateWalletInfo()
    ccinfo = walletInfoInDict.get(cc)
    if ccinfo is None:
        return None
    else:
        return float(ccinfo.get('avg_buy_price'))

def getCurrentBuyFunc(cc):
    global walletInfoInDict
    curObj = walletInfoInDict.get(cc)

    bal = curObj.get('balance')
    avgPrice = curObj.get('avg_buy_price')
    if bal is not None and avgPrice is not None:
        return float(bal) * float(avgPrice)
    else:
        return None

def cellValid(cc):
    global constDict
    global walletInfoInDict
    cur = getCurrentPrice(cc)
    avg = getCurrentAvgPrice2(cc)
    log2(cc + ", 현재가: " +str(cur) + ", 평단가: " + str(avg))

    if avg is not None:
        getCurrentBuy = getCurrentBuyFunc(cc)
        if getCurrentBuy is not None and getCurrentBuy > 1000000:
            log2(f"1,000,000 원 이상 투자 {getCurrentBuy}")
            return False
        elif getCurrentBuy is not None:
            log2(f"투자금: {getCurrentBuy}")

        validValue = (1 - avg / cur) * 100
        log2(f"상승률: {validValue} %")

        if validValue > constDict['earn_ratio']:
            return True
        else:
            return False
    else:
        return False

def cellCoin(cc):
    print(cc)
    flag = cellValid(cc)
    log2(f"Cell Valid Result: {flag}")
    if flag:
        upbit.sell_market_order(cc, walletInfoInDict[cc]['balance'])
        updateWalletInfo()
        with open("cell.txt", "a", encoding="utf-8") as f:
            f.write(log2(cc + ', ' + str(getCurrentPrice(cc))) + ', ' + str(walletInfoInDict[cc]['avg_buy_price']) + "\n")
    print('')

    return flag

def updateWalletInfo():
    global walletInfoInDict
    global walletInfo
    walletInfoInDict = {}
    walletInfo = upbit.get_balances()
    for coinInfo in walletInfo:
        if coinInfo['currency'] == "KRW":
            continue

        walletInfoInDict['KRW-' + coinInfo['currency']] = coinInfo

def getBuyUnitPrice():
    global walletInfo
    sum = 0
    for coinInfo in walletInfo:
        if coinInfo['currency'] == "KRW":
            sum += float(coinInfo['balance'])
            continue
        average = float(coinInfo['avg_buy_price'])
        volume = float(coinInfo['balance']) + float(coinInfo['locked'])
        sum += average * volume

    
    return sum / len(getTicker()) / constDict['re_buy_count']

def getCurrentAvgPrice(cc):
    updateWalletInfo()
    return walletInfoInDict[cc]['avg_buy_price']

def log2(st):
    print(datetime.datetime.now().strftime("%Y-%m-%d %H:%M") + ' >>> ' + st)
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M") + ' >>> ' + st

def log(prefix, surfix):
    print(str(prefix) + " >>> " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M") + ' ' + str(surfix))

def buyCoin(cc):
    valid = buyValid(cc)
    print(cc)
    log(cc, valid)
    print('')
    if valid:
        buyPrice = getBuyUnitPrice()
        buyOrder = upbit.buy_market_order(cc, buyPrice)
        log(cc, buyPrice)
        with open("buy.txt", "a", encoding="utf-8") as f:
            f.write(log2(cc + ', ' + str(getCurrentPrice(cc))) + ', ' + str(buyPrice) + "\n")
       
    updateWalletInfo()
        

def checkCurMarket(cc):
    global currentMarketDown
    global currentMarketUp
    df_cc = getCoinInfo(cc)

    openPrice = df_cc.iloc[-1]['open']
    closePrice = df_cc.iloc[-1]['close']

    ratio = ( closePrice / openPrice ) - 1

    if ratio >= 0:
        currentMarketUp.append(ratio)
    else:
        currentMarketDown.append(ratio)
    
def calcCurMarket():
    global currentMarketDown
    global currentMarketUp
    print('current market up / down')
    log(len(currentMarketUp), len(currentMarketDown))
    ratio = len(currentMarketDown) / (len(currentMarketDown) + len(currentMarketUp))
    retVal = int(ratio * 10)  
    log2('calc: ' + str(retVal) + ', ratio: ' + str(ratio))
    return retVal

def confirmConst():
    return constArrByMarket[calcCurMarket()]

# 초기화
updateWalletInfo()

# 사기

def main():
    global constDict
    global currentMarketDown
    global currentMarketUp

    while True:
        print('start time at ' + datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
        currentMarketDown = []
        currentMarketUp = []
        ccArr = getTicker()

        for cc in ccArr:
            try:
                print('cell process')
                checkCurMarket(cc)
                cellFlag = cellCoin(cc)
                if cellFlag:
                    continue
                print('buy process')
                buyCoin(cc)
                time.sleep(1)
                
            except Exception as e:
                print(f"Error: {e}")
                time.sleep(1)
                continue
        constDict = confirmConst()
        print(constDict)
        print('end time at ' + datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
        time.sleep(30)
    
main()
