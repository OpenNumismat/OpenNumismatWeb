import base64
import os
import sqlite3
from io import BytesIO
from fastapi import FastAPI, HTTPException, Security, Depends, Response
from fastapi.security.api_key import APIKeyHeader
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from PIL import Image
from starlette import status
from _version import __version__


DATA_PATH = 'data'
MAX_PREVIEW_IMAGE_HEIGHT = 54 * 4

API_KEY_NAME = "access_token"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)
API_KEY = os.getenv("API_KEY")

app = FastAPI(
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


async def get_api_key(header_key: str = Security(api_key_header)):
    if header_key == API_KEY:
        return header_key
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Could not validate API Key"
    )


def sqlite_connect(file):
    file_uri = f"file:{DATA_PATH}/{file}?mode=ro"
    return sqlite3.connect(file_uri, uri=True)


@app.get("/api/version")
def version():
    return __version__


@app.head("/api/filelist", dependencies=[Depends(get_api_key)]) # TODO: should be enough `get`
@app.get("/api/filelist", dependencies=[Depends(get_api_key)])
def filelist():
    root = Path(DATA_PATH).resolve()
    db_files = []
    for file_path in sorted(root.rglob('*.db'),
                            key=lambda x: str(x.relative_to(root)).casefold()):
        if file_path.is_file():
            rel_path = file_path.relative_to(root)

            if 'backup' not in rel_path.parts[:-1]:
                db_files.append(str(rel_path))
    return db_files


@app.get("/api/coins", dependencies=[Depends(get_api_key)])
def coins(f, search=None, sort=None, reverse: bool = False, status_filter=None, country_filter=None, year_filter=None,
          series_filter=None, type_filter=None, period_filter=None, mint_filter=None):
    file = f
    con = sqlite_connect(file)
    cur = con.cursor()

    sql = """
        SELECT coins.id, title, status, subjectshort, value, unit, year, mintmark, series, country
        FROM coins
    """

    params = []
    sql_filters = []
    if search:
        sql_filters.append("title LIKE ?")
        params.append(f"%{search}%")

    fields_map = {
        'status': status_filter,
        'country': country_filter,
        'year': year_filter,
        'series': series_filter,
        'type': type_filter,
        'period': period_filter,
        'mint': mint_filter,
    }
    for field, value in fields_map.items():
        if value:
            sql_filters.append(f"{field} = ?")
            params.append(value)
        elif value == '':
            sql_filters.append(f"{field} IS NULL OR {field} = ''")

    if sql_filters:
        sql += f" WHERE {' AND '.join(sql_filters)}"

    if sort:
        sql += f" ORDER BY {sort}"
    else:
        sql += " ORDER BY sort_id"
    if reverse:
        sql += " DESC"

    res = cur.execute(sql, params)
    data = res.fetchall()
    con.close()

    for i, record in enumerate(data):
        data[i] = list(record)

    return data


@app.get("/api/images", dependencies=[Depends(get_api_key)])
def coins(f):
    file = f
    con = sqlite_connect(file)
    cur = con.cursor()

    sql = """
        SELECT coins.id, images.image
        FROM coins LEFT OUTER JOIN images ON images.id = coins.image
    """

    res = cur.execute(sql)
    data = res.fetchall()
    con.close()

    for i, record in enumerate(data):
        data[i] = list(record)
        if data[i][1]:
            data[i][1] = base64.b64encode(data[i][1]).decode('utf-8')

    return data


@app.get("/api/filters", dependencies=[Depends(get_api_key)])
def filters(f, status: str | None = None, country: str | None = None, year: str | None = None,
            series: str | None = None, type: str | None = None, period: str | None = None, mint: str | None = None):
    file = f
    con = sqlite_connect(file)
    cur = con.cursor()

    fields_map = {
        'status': status,
        'country': country,
        'year': year,
        'series': series,
        'type': type,
        'period': period,
        'mint': mint,
    }
    result = {}

    for field in fields_map.keys():
        where_sql = []
        where_params = []

        for additional_field, value in fields_map.items():
            if additional_field == field:
                continue

            if value:
                where_sql.append(f"{additional_field}=?")
                where_params.append(value)
            elif value == '':
                where_sql.append(f"{additional_field} IS NULL OR {additional_field} = ''")

        if where_sql:
            where_sql_str = f"WHERE {' AND '.join(where_sql)}"
        else:
            where_sql_str = ''

        res = cur.execute(f"SELECT DISTINCT IFNULL({field},'') FROM coins {where_sql_str} ORDER BY {field}",
                          where_params)
        data = res.fetchall()

        result[field] = []
        for record in data:
            result[field].append(record[0])

    con.close()

    return result


@app.get("/api/coin_data", dependencies=[Depends(get_api_key)])
def coin_data(f, id):
    file = f
    coin_id = id
    con = sqlite_connect(file)
    cur = con.cursor()

    res = cur.execute("SELECT value FROM settings WHERE title='Version'")
    version = int(res.fetchall()[0][0])

    if version >= 11:
        join_buy_prices = """
LEFT JOIN prices buy_prices ON buy_prices.id = (
  SELECT id
  FROM prices
  WHERE coin_id = coins.id AND action = 'buy'
  ORDER BY id
  LIMIT 1
        )"""
        info_fields = ('coins.title', 'status', 'region', 'country', 'period', 'ruler', 'value', 'unit', 'type',
                       'series', 'subjectshort', 'issuedate', 'year', 'mintage', 'material',
                       'mint', 'mintmark', 'features', 'subject', 'coins.grade', 'buy_prices.date', 'buy_prices.price',
                       'storage', 'condition', 'coins.quantity', 'note', 'buy_prices.info',
                       'diameter', 'obversedesigner', 'reversedesigner',
                       'catalognum1', 'catalognum2', 'catalognum3', 'catalognum4',)
        sql = f"SELECT {','.join(info_fields)} FROM coins {join_buy_prices} WHERE coins.id=?"
    else:
        info_fields = ('coins.title', 'status', 'region', 'country', 'period', 'ruler', 'value', 'unit', 'type',
                       'series', 'subjectshort', 'issuedate', 'year', 'mintage', 'material',
                       'mint', 'mintmark', 'features', 'subject', 'grade', 'paydate', 'payprice',
                       'storage', 'condition', 'quantity', 'note', 'payinfo',
                       'diameter', 'obversedesigner', 'reversedesigner',
                       'catalognum1', 'catalognum2', 'catalognum3', 'catalognum4',)

        sql = f"SELECT {','.join(info_fields)} FROM coins WHERE coins.id=?"
    res = cur.execute(sql, (coin_id,))
    data = res.fetchall()
    con.close()

    result = list(data[0])

    return result


@app.get("/api/photo", dependencies=[Depends(get_api_key)])
def photo(f, id, type, max_height: int | None = None):
    file = f
    coin_id = id
    img_type = type
    con = sqlite_connect(file)
    cur = con.cursor()

    if img_type == 'obverse':
        res = cur.execute("""SELECT obverseimg.image FROM coins
            LEFT JOIN photos AS obverseimg ON coins.obverseimg = obverseimg.id
            WHERE coins.id=?""", (coin_id,))
    elif img_type == 'reverse':
        res = cur.execute("""SELECT reverseimg.image FROM coins
            LEFT JOIN photos AS reverseimg ON coins.reverseimg = reverseimg.id
            WHERE coins.id = ?""", (coin_id,))
    elif img_type == 'edge':
        res = cur.execute("""SELECT edgeimg.image FROM coins
            LEFT JOIN photos AS edgeimg ON coins.edgeimg = edgeimg.id
            WHERE coins.id = ?""", (coin_id,))
    elif img_type == 'photo1':
        res = cur.execute("""SELECT photo.image FROM coins
            LEFT JOIN photos AS photo ON coins.photo1 = photo.id
            WHERE coins.id = ?""", (coin_id,))
    elif img_type == 'photo2':
        res = cur.execute("""SELECT photo.image FROM coins
            LEFT JOIN photos AS photo ON coins.photo2 = photo.id
            WHERE coins.id = ?""", (coin_id,))
    elif img_type == 'photo3':
        res = cur.execute("""SELECT photo.image FROM coins
            LEFT JOIN photos AS photo ON coins.photo3 = photo.id
            WHERE coins.id = ?""", (coin_id,))
    elif img_type == 'photo4':
        res = cur.execute("""SELECT photo.image FROM coins
            LEFT JOIN photos AS photo ON coins.photo4 = photo.id
            WHERE coins.id = ?""", (coin_id,))
    else:
        res = cur.execute("""SELECT obverseimg.image, reverseimg.image FROM coins
            LEFT JOIN photos AS obverseimg ON coins.obverseimg = obverseimg.id
            LEFT JOIN photos AS reverseimg ON coins.reverseimg = reverseimg.id
            WHERE coins.id=?""", (coin_id,))

    data = res.fetchall()
    con.close()

    img = None
    if img_type == 'both':
        img1 = None
        img2 = None
        new_width1 = 0
        new_width2 = 0

        if not max_height:
            max_height = MAX_PREVIEW_IMAGE_HEIGHT

        if data[0][0]:
            img1 = Image.open(BytesIO(data[0][0]))
            aspect_ratio = img1.width / img1.height
            new_width1 = max_height * aspect_ratio
            img1.thumbnail((new_width1, max_height), Image.Resampling.LANCZOS)
            new_width1 = img1.width

        if data[0][1]:
            img2 = Image.open(BytesIO(data[0][1]))
            aspect_ratio = img2.width / img2.height
            new_width2 = max_height * aspect_ratio
            img2.thumbnail((new_width2, max_height), Image.Resampling.LANCZOS)
            new_width2 = img2.width

        total_width = new_width1 + new_width2
        new_img = Image.new("RGBA", (total_width, max_height), (0, 0, 0, 0))

        if img1:
            new_img.paste(img1, (0, 0))
        if img2:
            new_img.paste(img2, (new_width1, 0))

        if img1 or img2:
            buffered = BytesIO()
            new_img.save(buffered, format="WEBP", lossless=False, quality=80)
            img = buffered.getvalue()
    else:
        if data[0][0]:
            if max_height:
                img = Image.open(BytesIO(data[0][0]))
                aspect_ratio = img.width / img.height
                new_width = int(max_height * aspect_ratio)
                img.thumbnail((new_width, max_height), Image.Resampling.LANCZOS)

                buffered = BytesIO()
                img.save(buffered, format="WEBP", lossless=False, quality=80)
                img = buffered.getvalue()
            else:
                img = data[0][0]

    if img:
        return Response(content=img, media_type="image/webp")
    else:
        return ''


@app.get("/api/settings", dependencies=[Depends(get_api_key)])
def settings(f):
    field_ids = {
        13: 'status',
        75: 'region',
        4: 'country',
        6: 'period',
        74: 'ruler',
        10: 'type',
        11: 'series',
        12: 'subjectshort',
        9: 'issuedate',
        5: 'year',
        25: 'mintage',
        14: 'material',
        7: 'mint',
        8: 'mintmark',
        20: 'grade',
        40: 'paydate',
        41: 'payprice',
        67: 'storage',
        83: 'condition',
        71: 'quantity',
        1: 'title',
        68: 'features',
        52: 'note',
        61: 'subject',
        45: 'payinfo',
        17: 'diameter',
        56: 'obversedesigner',
    }

    file = f
    con = sqlite_connect(file)
    cur = con.cursor()

    res = cur.execute("SELECT * FROM settings")
    settings_data = res.fetchall()
    res = cur.execute(f"SELECT id, title FROM fields WHERE id IN ({','.join(map(str, field_ids))})")
    fields_data = res.fetchall()

    con.close()

    collection_settings = {'statuses': {}, 'fields': {}}

    for settings_entry in settings_data:
        title = settings_entry[0]
        val = settings_entry[1]
        if title == 'Version':
            collection_settings['version'] = int(val)
        elif title == 'Password':
            collection_settings['password'] = val
        elif title == 'Type':
            collection_settings['type'] = val
        elif title == 'convert_fraction':
            collection_settings[title] = (val.lower() in ('true', '1'))
        elif title == 'enable_bc':
            collection_settings[title] = (val.lower() in ('true', '1'))
        else:
            if title.endswith("_status_title"):
                key = title[:-len("_status_title")]
                collection_settings['statuses'][key] = val

    for field_data in fields_data:
        field_id = field_data[0]
        field_name = field_ids[field_id]
        field_title = field_data[1]
        collection_settings['fields'][field_name] = field_title

    return collection_settings


@app.get("/api/summary", dependencies=[Depends(get_api_key)])
def summary(f):
    collection_summary = {}

    file = f
    con = sqlite_connect(file)
    cur = con.cursor()

    res = cur.execute("SELECT count(*) FROM coins")
    data = res.fetchall()
    collection_summary['total_count'] = data[0][0]

    res = cur.execute("SELECT count(*) FROM coins WHERE status IN ('owned', 'ordered', 'sale', 'duplicate', 'replacement')")
    data = res.fetchall()
    collection_summary['count_owned'] = data[0][0]

    res = cur.execute("SELECT count(*) FROM coins WHERE status='wish'")
    data = res.fetchall()
    collection_summary['count_wish'] = data[0][0]

    res = cur.execute("SELECT count(*) FROM coins WHERE status='sold'")
    data = res.fetchall()
    collection_summary['count_sold'] = data[0][0]

    res = cur.execute("SELECT count(*) FROM coins WHERE status='bidding'")
    data = res.fetchall()
    collection_summary['count_bidding'] = data[0][0]

    res = cur.execute("SELECT count(*) FROM coins WHERE status='missing'")
    data = res.fetchall()
    collection_summary['count_missing'] = data[0][0]

    res = cur.execute("SELECT SUM(totalpayprice) FROM coins WHERE status IN ('owned', 'ordered', 'sale', 'sold', 'missing', 'duplicate', 'replacement') AND totalpayprice<>'' AND totalpayprice IS NOT NULL")
    data = res.fetchall()
    collection_summary['paid'] = data[0][0]

    res = cur.execute("SELECT SUM(payprice) FROM coins WHERE status IN ('owned', 'ordered', 'sale', 'sold', 'missing', 'duplicate', 'replacement') AND payprice<>'' AND payprice IS NOT NULL")
    data = res.fetchall()
    collection_summary['paid_without_commission'] = data[0][0]

    res = cur.execute("SELECT paydate FROM coins WHERE status IN ('owned', 'ordered', 'sale', 'sold', 'missing', 'duplicate', 'replacement') AND paydate<>'' AND paydate IS NOT NULL ORDER BY paydate LIMIT 1")
    data = res.fetchall()
    if data:
        collection_summary['first_purchase'] = data[0][0]

    con.close()

    return collection_summary


app.mount("/", StaticFiles(directory="static", html=True), name="static")


# Running app
if __name__ == '__main__':
    import uvicorn

    uvicorn.run("app:app", reload=True)
