<a className="gh-badge" href="https://datahub.io/core/nyse-other-listings"><img src="https://badgen.net/badge/icon/View%20on%20datahub.io/orange?icon=https://datahub.io/datahub-cube-badge-icon.svg&label&scale=1.25" alt="badge" /></a>

Ticker symbols and names of every security listed on the New York Stock Exchange and the other US exchanges outside Nasdaq (NYSE American, NYSE Arca, Cboe and the Texas Stock Exchange), updated daily from Nasdaq's symbol directory. For every US stock ticker, add the [Nasdaq listings](https://datahub.io/core/nasdaq-listings). In December 2026 the New York Stock Exchange itself listed about 2,800 securities, and only 71 were ETFs; NYSE Arca listed about as many, and all but 13 were. Overall about three in five are exchange-traded funds.

## Data

Data and documentation are available on [NASDAQ's official webpage](http://www.nasdaqtrader.com/trader.aspx?id=symboldirdefs).

The file used in this repository:
* [Other Exchanges Listed Securities](https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt)

Notes:

* Company Name is the part of Security Name before the first " - ". Most NYSE names have no such break, so they keep the type of share ("Common Stock").
* Test Listings are excluded in the final dataset

## Preparation

You need python plus pandas library tool installed to run the
scripts. You also probably need to be on Linux/Unix or Mac for the shell
scripts to work.


#### all datasets

***Creates all csv files and datapackage.json***

Run python script:

      python scripts/process.py


## License

This Data Package is licensed by its maintainers under the [Public Domain Dedication and License (PDDL)](http://opendatacommons.org/licenses/pddl/1.0/).

Refer to the [Copyright notice](http://www.nasdaqtrader.com/Trader.aspx?id=CopyDisclaimMain) of the source dataset for any specific restrictions on using these data in a public or commercial product. Copyright © 2010, The NASDAQ OMX Group, Inc. All rights reserved.

