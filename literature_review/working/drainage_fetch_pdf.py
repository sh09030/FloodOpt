exec(open('/Users/mac/Desktop/FYP/FloodOpt/literature_review/working/drainage_fetch.py').read().split('with concurrent.futures')[0])
urls={
'barreiro2023':'https://mdpi-res.com/d_attachment/sustainability/sustainability-15-00707/article_deploy/sustainability-15-00707.pdf',
'martinez2021':'https://mdpi-res.com/d_attachment/hydrology/hydrology-08-00110/article_deploy/hydrology-08-00110.pdf',
'sun2022':'https://mdpi-res.com/d_attachment/water/water-14-02986/article_deploy/water-14-02986.pdf',
'cui2025':'https://mdpi-res.com/d_attachment/water/water-17-00154/article_deploy/water-17-00154.pdf',
'dong2021':'https://mdpi-res.com/d_attachment/ijerph/ijerph-18-07586/article_deploy/ijerph-18-07586.pdf',
'park2026':'https://mdpi-res.com/d_attachment/water/water-18-02859/article_deploy/water-18-02859.pdf',
'oraei2012':'https://hess.copernicus.org/articles/16/4531/2012/hess-16-4531-2012.pdf',
'rtc2024':'https://par.nsf.gov/servlets/purl/10538689',
'adeogun2015':'https://link.springer.com/article/10.1016/j.wsj.2015.12.001'}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex: a=list(ex.map(lambda kv:get(*kv),urls.items()))
(B/'fetch_pdf_status.json').write_text(json.dumps(a,indent=2)); print(json.dumps(a,indent=2))
