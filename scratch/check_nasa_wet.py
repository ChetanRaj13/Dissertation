import json
import os
import pandas as pd
import numpy as np

nasa_file = r'DATA/climate_cache/nasa_power/mumbai_suburban_maharashtra.json'
with open(nasa_file, 'r') as f:
    d = json.load(f)
p = d['properties']['parameter']
print("NASA parameters:", p.keys())
t2m = pd.Series(p['T2M_MAX'])
wet = pd.Series(p['T2MWET'])
print("T2MWET sample:")
print(wet.head())
print("T2MWET summary:")
print(wet.describe())
