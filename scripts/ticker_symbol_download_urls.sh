# Ticker Symbol Downloads

wget "http://www.nasdaq.com/screening/companies-by-name.aspx?exchange=amex&render=download" -O NQ_AMEX.csv /y
wget "http://www.nasdaq.com/screening/companies-by-name.aspx?exchange=nyse&render=download" -O NQ_NYSE.csv /y
wget "http://www.nasdaq.com/screening/companies-by-name.aspx?exchange=nasdaq&render=download" -O NQ_NASDAQ.csv /y
wget "http://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt" -O NT_nasdaqlisted.txt /y
wget "http://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt" -O NT_otherlisted.txt /y
