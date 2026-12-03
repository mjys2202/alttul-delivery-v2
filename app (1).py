from pathlib import Path
import pandas as pd
import streamlit as st
from calculator import compare,best
from ai_parser import analyze,money
P=Path(__file__).parent
st.set_page_config(page_title='알뜰배달단',page_icon=str(P/'logo.png'),layout='centered')
st.markdown('''<style>.block-container{max-width:850px;padding-top:2rem} h1,h2,h3{color:#17385D} [data-testid="stMetric"]{background:white;border:1px solid #dce8eb;border-radius:16px;padding:14px} [data-testid="stToolbar"]{display:none} #MainMenu,footer{visibility:hidden} .stButton button{border-radius:12px} </style>''',unsafe_allow_html=True)
a,b=st.columns([1,3],vertical_alignment='center'); a.image(str(P/'logo.png'),width=110); b.title('알뜰배달단'); b.caption('오늘의 주문, 더 알뜰하게')
menus=pd.read_csv(P/'menus.csv'); shops=pd.read_csv(P/'restaurants.csv'); coupons=pd.read_csv(P/'coupons.csv')
won=lambda n:f'{int(n):,}원'
mode=st.radio('주문 정보 입력',['등록 음식점','AI 주문 분석','직접 입력'],horizontal=True)
if mode=='AI 주문 분석':
    st.caption('주소·전화번호를 가린 사진만 업로드하세요. 사진은 분석 시 Google Gemini로 전송됩니다.')
    files=st.file_uploader('메뉴판 · 장바구니 · 쿠폰 · 배달비',type=['png','jpg','jpeg','webp'],accept_multiple_files=True)
    consent=st.checkbox('이미지의 외부 AI 전송에 동의합니다.')
    if st.button('Gemini AI로 분석하기',type='primary',disabled=not(files and consent)):
        st.session_state.pop('ai', None)
        try:
            if len(files)>10 or sum(f.size for f in files)>15*1024*1024: raise ValueError('최대 10장, 합계 15MB')
            with st.spinner('주문 정보를 분석 중입니다…'):
                st.session_state.ai=analyze(files,st.secrets['GEMINI_API_KEY'],st.secrets.get('GEMINI_MODEL','gemini-2.5-flash'))
                st.session_state.rev=st.session_state.get('rev',0)+1
        except Exception as e:
            st.error("AI 분석 실패")
            st.write("오류 유형:", type(e).__name__)
            if isinstance(e, RuntimeError) and e.__cause__:
                st.write("분석 단계:", str(e))
            st.write("상태 코드:", getattr(e, "code", "확인 불가"))
            st.write("오류 상태:", getattr(e, "status", "확인 불가"))
            if e.__cause__:
                st.write("내부 오류 유형:", type(e.__cause__).__name__)
    if st.button('AI 결과 초기화'):
        st.session_state.pop('ai',None); st.session_state.rev=st.session_state.get('rev',0)+1; st.rerun()
    data=st.session_state.get('ai',{})
    if not data: st.info('사진 분석 후 정보를 확인하세요.'); st.stop()
    with st.expander('AI 추출 결과 확인'):
        st.json(data)
    st.warning('AI 추출값은 오류가 있을 수 있습니다. 원본과 비교하고 미확인 값은 직접 입력하세요.')
else: data={}
rev=str(st.session_state.get('rev',0)) if mode=='AI 주문 분석' else ''
key=mode+rev
st.subheader('01 음식점과 메뉴')
if mode=='등록 음식점':
    shop=st.selectbox('음식점',shops.restaurant.unique()); key+=shop
    m=menus[(menus.restaurant==shop)&menus.price.notna()].copy(); m=m[~m.category.str.contains('주류',na=False)]
    labels={int(r.menu_id):f'{r.menu_name} · {won(r.price)}' for r in m.itertuples()}; prices={int(r.menu_id):int(r.price) for r in m.itertuples()}
    q=st.text_input('메뉴 검색',key=key+'q'); selected=st.session_state.get(key+'sel',[])
    options=[i for i in labels if q.lower() in labels[i].lower() or i in selected]
    selected=st.multiselect('주문할 메뉴 (각 1개)',options,format_func=lambda i:labels[i],key=key+'sel')
    food=st.number_input('현재 음식 금액',min_value=0,value=sum(prices[i] for i in selected),step=100,key=key+str(selected)+'food')
    menu_rows=[{'name':r.menu_name,'price':int(r.price),'category':r.category} for r in m.itertuples()]
else:
    shop=st.text_input('음식점명',value=str(data.get('restaurant') or ''),key=key+'shop')
    food=st.number_input('현재 음식 금액 (미확인 시 직접 입력)',min_value=0,value=money(data.get('food')) or 0,step=100,key=key+'food')
    menu_rows=[r for r in (data.get('menus') or []) if isinstance(r,dict) and isinstance(r.get('name'),str) and money(r.get('price')) is not None]
    if menu_rows:
        edited=st.data_editor(pd.DataFrame(menu_rows)[['name','price','category']] if all('category' in r for r in menu_rows) else pd.DataFrame(menu_rows).reindex(columns=['name','price','category']),num_rows='dynamic',hide_index=True,key=key+'editor')
        menu_rows=[r for r in edited.to_dict('records') if isinstance(r.get('name'),str) and pd.notna(r.get('price')) and 0<=r['price']<=10000000]
        export=pd.DataFrame([dict(menu_id=i+1,restaurant=shop,category=r.get('category'),menu_name=r['name'],price=int(r['price']),displayed_discount_price=None,source_image='AI 검토 필요') for i,r in enumerate(menu_rows)])
        st.download_button('검토한 메뉴 CSV 내보내기',export.to_csv(index=False).encode('utf-8-sig'),'new_menus.csv','text/csv')
member=st.toggle('배민클럽 가입 중',key=key+'member')
st.subheader('02 추가 메뉴 및 할인')
extra_mode=st.radio('추가 메뉴',['자동 추천 (사이드·음료 1개)','직접 가격 입력','추가하지 않음'],key=key+'extra')
extras=[('추가 없음',0)]
if extra_mode.startswith('자동'):
    extras += [(r['name'],int(r['price'])) for r in menu_rows if any(x in str(r.get('category')) for x in ['사이드','음료','소스']) and r['price']>0]
    if len(extras)==1: st.caption('추천 가능한 사이드 데이터가 없습니다. 직접 가격 입력을 이용하세요.')
elif extra_mode.startswith('직접'):
    x=st.number_input('추가 메뉴 가격',min_value=0,value=2000,step=100,key=key+'extra_price'); extras += [('직접 입력 메뉴',x)] if x else []
methods=[]
names=['한집배달','알뜰배달','가게배달','픽업']
if mode=='등록 음식점':
    d=shops[shops.restaurant==shop]; defaults={r.delivery_type:r._asdict() for r in d.itertuples()}; names=list(defaults)
    c=coupons[coupons.restaurant==shop]; discount=int(c.iloc[0].discount) if len(c) else 0; threshold=int(c.iloc[0].min_order) if len(c) else 0
    for n,r in defaults.items(): r.update(discount=discount if n in ['알뜰배달','픽업'] else 0,coupon_min=threshold if n in ['알뜰배달','픽업'] else 0)
else: defaults={r.get('name'):r for r in (data.get('methods') or []) if isinstance(r,dict) and r.get('name') in names}
allowed=st.multiselect('비교할 수령 방식',names,default=list(defaults),key=key+'allowed')
st.caption('쿠폰은 방식별 1회 적용. 등록 데이터의 쿠폰 적용 방식 및 픽업 최소금액은 실제 앱에서 확인하세요.')
missing=False
for n in allowed:
    r=defaults.get(n,{})
    with st.expander(n+' · 배달비 및 할인 조건',expanded=mode!='등록 음식점'):
        vals={}; cols=st.columns(2)
        for i,(field,label) in enumerate([('min_order','최소 주문금액'),('nonmember_fee','비회원 배달비'),('member_fee','회원 배달비'),('discount','쿠폰 할인금액'),('coupon_min','쿠폰 적용 기준')]):
            v=r.get(field); v=int(v) if pd.notna(v) and isinstance(v,(int,float)) else None
            if field=='min_order' and mode=='등록 음식점' and v is None and n=='픽업': v=0
            vals[field]=cols[i%2].number_input(label,min_value=0,value=v,step=100,key=key+n+field,placeholder='미확인')
        if vals['discount']==0 and vals['coupon_min'] is None: vals['coupon_min']=0
        if any(v is None for v in vals.values()): missing=True
        else: methods.append(dict(delivery_type=n,**vals))
confirmed=st.checkbox('입력값과 쿠폰 적용 조건을 확인했습니다.',key=key+'confirmed')
st.subheader('03 최저 결제금액')
if food<=0 or not allowed or missing or not confirmed: st.info('음식 금액, 수령 방식 및 모든 비교 조건을 입력하고 확인해 주세요.'); st.stop()
rows=compare(food,extras,methods,member); winners=best(rows)
if not winners: st.warning('주문 가능한 조합이 없습니다.'); st.stop()
st.metric('이번 주문 최저가',won(winners[0]['final']))
for r in winners: st.success(f"{r['method']} · {r['extra']} | 음식 {won(r['food'])} + 배달 {won(r['tip'])} − 할인 {won(r['discount'])}")
summary=[]
for n in allowed:
    rr=[r for r in rows if r['method']==n]; base=rr[0]; added=best(rr[1:]); summary.append({'수령 방식':n,'현재 주문':won(base['final']) if base['final'] is not None else '불가 · 부족 '+won(base['shortage']),'추가 메뉴 최저가':won(added[0]['final']) if added else '—','추천 추가 메뉴':', '.join(dict.fromkeys(r['extra'] for r in added)) if added else '—'})
st.dataframe(summary,hide_index=True,use_container_width=True)
with st.expander('전체 계산 결과'): st.dataframe(pd.DataFrame(rows),hide_index=True)
st.subheader('04 멤버십 경제성')
a,b=st.columns(2); fee=a.number_input('월 구독료',min_value=0,value=3990,step=10); count=b.number_input('월 주문 횟수',min_value=0,value=4,step=1)
n=best(compare(food,extras,methods,False)); y=best(compare(food,extras,methods,True))
if n and y:
    nv,yv=n[0]['final'],y[0]['final']; x,z=nv*count,yv*count+fee; a,b=st.columns(2); a.metric('미가입 월 지출',won(x)); b.metric('가입 월 지출',won(z)); st.info(f'가입이 월 {won(x-z)} 저렴' if x>z else f'미가입이 월 {won(z-x)} 저렴' if z>x else '월 지출 동일')
    if nv>yv: st.caption(f'월 {fee//(nv-yv)+1}회 이상 주문하면 가입이 더 저렴합니다.')
st.caption('같은 주문 및 쿠폰 조건이 반복된다고 가정합니다. 실제 배민과 연동되지 않는 교육용 앱입니다. 로고: ChatGPT(OpenAI) 활용 제작.')
