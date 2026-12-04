import numpy as np
import pandas as pd
from utils.paths import DATA_DIR

def generate_data():

    rng=np.random.default_rng(42)
    products={'Laptop':(3200,'Elektronika'),'Monitor':(850,'Elektronika'),'Mysz':(75,'Akcesoria'),'Klawiatura':(180,'Akcesoria'),'Sluchawki':(260,'Akcesoria')}
    rows=[]

    for i in range(1500):
        day=pd.Timestamp('2025-01-01')+pd.Timedelta(days=int(rng.integers(0,365)))
        p=str(rng.choice(list(products)))
        price,cat=products[p]
        q=int(rng.integers(1,9))
        region=str(rng.choice(['Wroclaw','Krakow','Warszawa','Gdansk']))
        rows.append({'order_id':i+1,'date':day.date().isoformat(),'product':p,'category':cat,'quantity':q,'price':price,'region':region,'revenue':q*price})

    df=pd.DataFrame(rows)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATA_DIR / 'sales.csv',index=False)
    print('Generated',len(df),'rows')
