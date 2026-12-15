# Data-Anomaly-Investigation
#### A short project of data anomaly inspection, with Python to get the data through API, and SQL to manage and analyse the data.

## Purpose
This project is to inspect if there are any unusual characters, elements, or inconsistencies of data retrieved using API; in this case we connected to the Environment Agency flood monitoring. We call this activity 'API call', it is a request made by a client to the systems endpoint, in order to fetch data. With this, API (Application Programming Interface), lets us gain or exchange information by triggering some response.

## Methods
As mentioned above, this project incorporates Python 'requests' library. This library is specified for accessing a system's API by sending a request that contains specified parameters, such as timeout, limit, and offset. Timeout is how long the request waits for a response before stopping, limit is how many rows the result would be from each API call, and offset is where the page starts.

## Execution

### 1. Establishing Initial Call

Firstly, I tried to check whether the API request I made was successful or not:

```
import requests

url = 'https://environment.data.gov.uk/flood-monitoring/id/floods'
r = requests.get(f"{url}/id/stations", params={"limit": 50}, timeout=30)

print(r.status_code)
```

This gave results `404`, which means the request resulted an error: the page was 'Not Found'. After some checks, it turned out that the error was in the url: 'https://environment.data.gov.uk/flood-monitoring/id/floods/id/stations', which does not exist based on the [Environmental Agency API reference](https://environment.data.gov.uk/flood-monitoring/doc/reference). 

Then I resolved this issue by correcting the url.

```
import requests

url = 'https://environment.data.gov.uk/flood-monitoring'
r = requests.get(f"{url}/id/stations", params={"limit": 50}, timeout=30)

print(r.status_code)
```
The result was `400`, which means it can establish a connection to the page, but it's 'Bad Request' because the request is still invalid. It turned out that there is a typo in the parameter; it should be {"_limit": 50}.

After the fixing, the status was `200`, which is a successful connection.

### 2. First Anomaly

Then I added some arguments, such as `.json()` to convert the data into json form, which is to examine the data elements, to get more details about the data, such as the keys, and the data lengths.

```
import requests

url = 'https://environment.data.gov.uk/flood-monitoring'
r = requests.get(f"{url}/id/stations", params={"_limit": 50}, timeout=30)

print(r.status_code)
print(r.url)

data = r.json()
print(data.keys())
print(len(data["items"]))
print(len(data["items"][0]))
```
Result:

`200`

`https://environment.data.gov.uk/flood-monitoring/id/stations?_limit=50`

`dict_keys(['@context', 'meta', 'items'])`

`34`

`17`

Next, I modified the request: put the `{"_limit" : 100}`, so the maximum rows expected would be 100, and `timeout = 50`. The rest is the same.

Here is the result:

`200`

`https://environment.data.gov.uk/flood-monitoring/id/stations?_limit=100`

`dict_keys(['@context', 'meta', 'items'])`

`73`

`17`

The results were pretty much identical; the argument `print(len(data["items"]))` got different results because the _limit parameter differences, 50 and 100. The timeout parameter doesn't really add big difference, only it waits differently to call the data. But the fact that both arguments created results lower than the parameter; _limit 50 gave 34 results, and _limit 100 gave 73 results.

### 3. Second Anomaly

To investigate more, I checked the differences of measures across stations. I compared the results of some numbers of limit: 25, 50, and 100.

```
fetch_data = []

url = 'https://environment.data.gov.uk/flood-monitoring'

for limit in (25, 50, 100):
    r = requests.get(f"{url}/id/stations", params={"_limit": limit}, timeout=30)

    if r.status_code != 200:
        print(limit, "->", r.status_code, r.text[:200])
        continue

    items = r.json()["items"]

    n_measures = 0
    for s in items:
        m = s.get("measures")
        if isinstance(m, list):
            n_measures += len(m)
        elif isinstance(m, dict):
            n_measures += 1

    fetch_data.append({"limit": limit, "stations":len(items), "measures": n_measures})

for row in fetch_data:
    print(row)
```

Results:

`{'limit': 25, 'stations': 20, 'measures': 25}`

`{'limit': 50, 'stations': 34, 'measures': 50}`

`{'limit': 100, 'stations': 73, 'measures': 99}`

From this result, we found out that the limit applies to rows of measures and not stations. But still, the last result (99) was less than the parameter (100), which needs another investigation.

### 4. Pagination with `_offset`

Parameter `_offset` is about how many rows to skip before the page starts, similar to OFFSET argument on SQL. With this `_offset` argument, we can look for measures in each page, duplicates of stations or measures, and if there is still unexplained anomaly. I paged through the first four pages at limits 25, 50 and 100, counting the measures on each page and tracking which stations appeared on more than one page.

The core of it is:

```
for limit in (25, 50, 100):
    for page in range(4):
        offset = page * limit
        items = get_page(limit, offset)
        n_measures = sum(
            len(s["measures"]) if isinstance(s.get("measures"), list)
            else 1 if isinstance(s.get("measures"), dict) else 0
            for s in items
        )
```
You can see the full script in fetch_pages.py[]

Here are the results of each _offset and _limit:

```
{'limit': 25, 'offset': 0, 'stations': 20, 'measures': 25}
{'limit': 25, 'offset': 25, 'stations': 14, 'measures': 25}
{'limit': 25, 'offset': 50, 'stations': 19, 'measures': 25}
{'limit': 25, 'offset': 75, 'stations': 21, 'measures': 24}
{'limit': 50, 'offset': 0, 'stations': 34, 'measures': 50}
{'limit': 50, 'offset': 50, 'stations': 40, 'measures': 49}
{'limit': 50, 'offset': 100, 'stations': 33, 'measures': 50}
{'limit': 50, 'offset': 150, 'stations': 41, 'measures': 50}
{'limit': 100, 'offset': 0, 'stations': 73, 'measures': 99}
{'limit': 100, 'offset': 100, 'stations': 74, 'measures': 100}
{'limit': 100, 'offset': 200, 'stations': 66, 'measures': 100}
{'limit': 100, 'offset': 300, 'stations': 70, 'measures': 100}
```

If we look closely, only 9 of 12 pages give complete measures. There are 3 pages that is one short:

```
{'limit': 25, 'offset': 75, 'stations': 21, 'measures': 24}
{'limit': 50, 'offset': 50, 'stations': 40, 'measures': 49}
{'limit': 100, 'offset': 0, 'stations': 73, 'measures': 99}
```

Why they were short one measure? Station 067027_TG 127 has no measures but still takes one row. Summing the measures before it showed it sits at row 75, which falls inside all three short pages and none of the others. This was done with this check:

```
no_measures = {s["stationReference"] for items in pages.values()
               for s in items if not s.get("measures")}
print(no_measures)
```

Also, a station split across pages. L08015 appeared on two pages at limits 25 and 50, because the page boundary at row 50 falls inside it:

```
0 ['L08015-level-stage-i-15_min-m']
50 ['L08015-level-stage-i-15_min----']
```

The first number of each line is the offset parameter, the argument inside '' is the measure, and each measure ID ends with its unit, which is stored in `unitName` field (m and ---). These measurements come from same station (L08015).

This was done with a different check:

```
for offset in (0, 50):
    for s in pages[(50, offset)]:
        if s["stationReference"] == "L08015":
            m = s["measures"]
            for x in (m if isinstance(m, list) else [m]):
                print(offset, x)
```

It is not tested that whether the paging through API and keys records by `stationReference` could overwrite one page's measure with other's.

It's easier to further examine the data in a tabular form. This can be done by saving these pages into json line (jsonl) form, then open it on SQL.

### Further Data Investigation with SQL

This project run the SQL queries on AWS Athena platform for convenience, given that the creator already have an AWS account and S3 buckets available to use. The pages were converted to JSON Lines ([results.jsonl](results/results.jsonl), one station record per line), uploaded to S3, and exposed as an external table. Each row carries page_limit and page_offset, so overlapping pages can be separated.

Steps:
A. Create an External Table
B. Run checks:
   1. stations with no measures,
   2. stations appearing on more than one page at the same limit,
   3. "---" unit,
   4. whether the "---" unit has a duplicate.

A. Create an External Table
```
create external table stations_api (
stationReference string,
label string,
lat double,
lon double,
status string,
riverName string,
page_limit int,
page_offset int,
measures array<struct<
id:string, parameter:string, qualifier:string,
period:int, unitName:string>>
)

row format serde 'org.openx.data.jsonserde.JsonSerDe'
location 's3://sql-practice-with-jsonapi/data/';
```

On the table creation queries above, I specified the location as my S3 bucket that holds the .jsonl file.

Since the limit 25, 50 and 100 runs read overlapping rows, queries in Check 2, 3, and 4 are filtered or grouped by `page_limit`.

#### Check 1: Stations with no measures

```
select distinct stationReference
from stations_api
where cardinality(measures) = 0;
```

Results:

![Check-1_result](images/check1-sql.png)

#### Check 2: Stations on more than one page

```
select page_limit, 
stationReference, 
count (*) as pages_seen
from stations_api
group by 1, 2
having count(*) > 1;
```

Results:

![Check-2_result](images/check2-sql.png)

#### Check 3: Units

```
select m.parameter, m.qualifier, m.unitName, count(*) as n
from stations_api
cross join unnest(measures) as t(m)
where page_limit = 100
group by m.parameter, m.qualifier, m.unitName
order by n desc;
```

Results:

![Check-3_result](images/check3-sql.png)


#### Check 4: Do the --- measures have a duplicate?

```
select stationreference, m.parameter, m.qualifier, m.period,
       count(*) as n_measures,
       array_agg(m.unitName) as units
from stations_api
cross join unnest(measures) as t(m)
where page_limit = 100
group by stationreference, m.parameter, m.qualifier, m.period
having count(*) > 1 and bool_or(m.unitName = '---')
order by n_measures desc;
```
Result:

![Check-4_result](images/check4-sql.png)

The result image above was trimmed, you can check the [check-4 csv](results/check4-sibling_units.csv) for the full result.

### Summary

| Finding | Status |
|---|---|
| `_limit` counts rows, not stations | Confirmed |
| A station can be split across pages (`L08015`) | Confirmed |
| A station with no measures takes one row (`067027_TG 127`) | Confirmed |
| `---` appears as a unit on 33 of 399 sampled measures, each with a real-unit sibling | Observed; cause not established |

The cause of `---` is unresolved. It could be a placeholder, a duplicate registration or a data loading issue.

### Limitations
- The sample is rows 0 to 399 in the API's own order, not a random sample, so say "of the sampled measures" and never "of all measures".
- This is a live beta API (version 0.9), so results may change. Add the date you collected the data.
- Not investigated: mixed qualifiers, units such as V and m/s on level measures, and response times.

### Python files

1. [Python file to fetch pages](files/fetch_pages_api.py) : Calls API & saves pages.json
2. [Python file to analyse pages](files/analyse_json_from_API.py) : Loads the pages.json and run the checks
3. [Python file to prepare for jsonl](files/prepare_jsonl.py) : Converts pages.json to JSON Lines format for SQL (AWS Athena)
