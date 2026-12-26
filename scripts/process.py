''' process.py

    Grab stock listing data from Nasdaq FTP

    - Downloads data from FTP
    - Does some basic cleaning
    - Creates 4 csv files:
        (nasdaq full, nasdaq just symbol/names, all other, nyse only)
    - Creates datapackage.json file w/ schema

    Data Source: https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt
    Data Documentation: http://www.nasdaqtrader.com/trader.aspx?id=symboldirdefs

    Author: Joe Hand
'''
import pandas as pd
import json
import os

PACKAGE_NAME = 'nyse-other-listings'
PACKAGE_TITLE = 'NYSE and other U.S. stock listings'
# The lead sentence is computed from the data on every run (see _description).
PACKAGE_DESCRIPTION_TAIL = (
    'Ticker symbols and names for NYSE, NYSE American, NYSE Arca, Cboe and Texas Stock Exchange listings, '
    'updated daily from Nasdaq\'s symbol directory.'
)

EXCHANGE_NAMES = {'N': 'NYSE', 'P': 'NYSE Arca', 'Z': 'Cboe BZX', 'A': 'NYSE American', 'F': 'Texas Stock Exchange'}

VIEWS = [
    {
        'name': 'listings-by-exchange',
        'title': 'The NYSE lists mostly company shares; NYSE Arca and Cboe list mostly ETFs',
        'description': 'Securities listed on each U.S. exchange outside Nasdaq, split into '
                       'exchange-traded funds and everything else (shares, preferreds, units, warrants).',
        'resources': ['other-listed'],
        'specType': 'vega-lite',
        'spec': {
            'width': 'container',
            'height': 220,
            'transform': [
                {'calculate': "{'N':'NYSE','P':'NYSE Arca','Z':'Cboe BZX','A':'NYSE American','F':'Texas Stock Exchange'}[datum.Exchange] || 'Other'",
                 'as': 'Exchange name'},
                {'calculate': "(datum.ETF === true || datum.ETF === 'Y') ? 'ETFs' : 'Shares and other securities'",
                 'as': 'Type'},
            ],
            'mark': {'type': 'bar'},
            'encoding': {
                'y': {'field': 'Exchange name', 'type': 'nominal', 'sort': '-x',
                      'axis': {'title': None}},
                'x': {'aggregate': 'count', 'type': 'quantitative',
                      'axis': {'title': 'Securities listed', 'format': ',d'}},
                'color': {'field': 'Type', 'type': 'nominal',
                          'scale': {'domain': ['Shares and other securities', 'ETFs'],
                                    'range': ['#111827', '#8b929d']},
                          'legend': {'title': None, 'orient': 'top'}},
                'tooltip': [
                    {'field': 'Exchange name', 'type': 'nominal', 'title': 'Exchange'},
                    {'field': 'Type', 'type': 'nominal', 'title': 'Type'},
                    {'aggregate': 'count', 'type': 'quantitative', 'title': 'Securities', 'format': ',d'},
                ],
            },
        },
    }
]

LICENSES = [
    {
        'name': 'ODC-PDDL-1.0',
        'path': 'https://opendatacommons.org/licenses/pddl/',
        'title': 'Open Data Commons Public Domain Dedication and License'
    }
]

SOURCES = [
    {
        'name': 'NASDAQ Trader Symbol Directory',
        'path': 'http://www.nasdaqtrader.com/trader.aspx?id=symboldirdefs',
        'title': 'NASDAQ Trader Symbol Directory Definitions'
    }
]

RESOURCE_DESCRIPTIONS = {
    'nyse-listed': (
        'Securities listed on the New York Stock Exchange (NYSE), filtered from the '
        'NASDAQ other-listed file where Exchange = N. Contains ACT symbol and company name only.'
    ),
    'other-listed': (
        'All securities listed on exchanges other than NASDAQ: NYSE (N), NYSE American (A), '
        'NYSE Arca (P), Cboe BZX (Z) and Texas Stock Exchange (F). Test issues are excluded. Company Name is derived '
        'from Security Name by taking the text before the first " - ".'
    ),
}

FIELD_DESCRIPTIONS = {
    'ACT Symbol': 'Ticker symbol used in the Automated Confirmation of Transactions (ACT) system.',
    'Company Name': 'Company name parsed from Security Name by taking the text before the first " - ".',
    'Security Name': 'Full security name as published in the NASDAQ symbol directory.',
    'Exchange': 'Exchange where the security is listed: N=NYSE, A=NYSE American, P=NYSE Arca, Z=Cboe BZX, F=Texas Stock Exchange.',
    'CQS Symbol': 'Consolidated Quotation System (CQS) symbol used for trade reporting.',
    'ETF': 'Indicates whether the security is an Exchange-Traded Fund (Y=yes, N=no).',
    'Round Lot Size': 'Standard trading unit (round lot) size in number of shares.',
    'Test Issue': 'Indicates whether the listing is a test issue (Y=yes, N=no). Always N in this file as test issues are excluded.',
    'NASDAQ Symbol': 'NASDAQ trading symbol for the security.',
}

# Fields whose Y/N values map to Frictionless boolean type
BOOLEAN_FIELDS = {'ETF', 'Test Issue'}

# NYSE and other exchanges
other_listings = 'https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt'


def process():
    try:
        # Load the data from the provided FTP link
        other = pd.read_csv(other_listings, sep='|', keep_default_na=False,
                            storage_options={'User-Agent': 'DataHub (datahub.io)'})

        other = _clean_data(other)

        # Create a few other data sets
        nyse = other[other['Exchange'] == 'N'][['ACT Symbol', 'Company Name']]  # NYSE Only

        # (dataframe, filename) datasets we will put in schema & create csv
        datasets = [(nyse, 'nyse-listed'), (other, 'other-listed')]

        # Ensure data directory exists
        os.makedirs('data', exist_ok=True)

        for df, filename in datasets:
            df.to_csv(f'data/{filename}.csv', index=False)

        # Create datapackage.json
        with open("datapackage.json", "w") as outfile:
            json.dump(_create_datapackage(datasets, _description(other)), outfile, indent=4, sort_keys=True)

    except Exception as e:
        print(f"Error processing data: {e}")
        raise


def _clean_data(df):
    df = df.copy()

    # Remove test listings
    df = df[df['Test Issue'] == 'N'].copy()
    df['Round Lot Size'] = df['Round Lot Size'].astype(int)

    # Create New Column with Just Company Name
    df['Company Name'] = df['Security Name'].apply(lambda x: x.split(' - ')[0].strip())

    # Move 'Company Name' to 2nd Column
    cols = list(df.columns)
    cols.insert(1, cols.pop(-1))

    # Replacing df.ix with df.loc
    df = df.loc[:, cols]  # Using loc for label-based indexing

    return df


def _create_file_schema(df, filename):
    fields = []
    for name, dtype in zip(df.columns, df.dtypes):
        if name in BOOLEAN_FIELDS:
            field = {
                'name': name,
                'description': FIELD_DESCRIPTIONS.get(name, ''),
                'type': 'boolean',
                'trueValues': ['Y'],
                'falseValues': ['N'],
            }
        elif str(dtype) == 'object' or str(dtype) == 'bool':
            field = {
                'name': name,
                'description': FIELD_DESCRIPTIONS.get(name, ''),
                'type': 'string',
            }
        else:
            field = {
                'name': name,
                'description': FIELD_DESCRIPTIONS.get(name, ''),
                'type': 'number',
            }
        fields.append(field)

    return {
        'name': filename,
        'description': RESOURCE_DESCRIPTIONS.get(filename, ''),
        'path': f'data/{filename}.csv',
        'format': 'csv',
        'mediatype': 'text/csv',
        'schema': {'fields': fields}
    }


def _say(n):
    '''Round a count the way a person says it: 7,696 -> "about 7,700".'''
    if n < 100:
        return str(n)
    digits = len(str(n)) - 2
    r = int(round(n, -digits))
    return ('about ' if r != n else '') + f'{r:,}'


def _description(other):
    is_etf = other['ETF'].astype(str).str.upper().isin(['Y', 'TRUE'])
    is_nyse = other['Exchange'] == 'N'
    total = len(other)
    etf_pct = round(100 * is_etf.sum() / total) if total else 0
    nyse = int(is_nyse.sum())
    nyse_etf = int((is_nyse & is_etf).sum())
    total_s = _say(total)
    lead = (f'{total_s[0].upper()}{total_s[1:]} securities are listed on U.S. exchanges other than Nasdaq, '
            f'and {etf_pct}% are exchange-traded funds. The New York Stock Exchange itself lists '
            f'{_say(nyse)}, only {_say(nyse_etf)} of them ETFs.')
    return lead + ' ' + PACKAGE_DESCRIPTION_TAIL


def _create_datapackage(datasets, description):
    resources = []
    for df, filename in datasets:
        resources.append(_create_file_schema(df, filename))

    return {
        'name': PACKAGE_NAME,
        'title': PACKAGE_TITLE,
        'description': description,
        'licenses': LICENSES,
        'sources': SOURCES,
        'resources': resources,
        'views': VIEWS,
    }


if __name__ == '__main__':
    process()
