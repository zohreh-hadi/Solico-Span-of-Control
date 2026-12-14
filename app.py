"""Streamlit entry point for OD4. Uploaded source data is not cached globally."""
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from engine import process, BASE
from build import render

st.set_page_config(page_title='سولیکو | توسعه سازمان', layout='wide')
st.markdown('<style>section.main, [data-testid="stMain"] {direction:rtl} .block-container {padding-top:3.5rem}</style>', unsafe_allow_html=True)
if 'report' not in st.session_state:
    st.image(str(BASE/'assets/solico.png'), width=84)
    st.title('سولیکو | توسعه سازمان')
    st.caption('تحلیل ساختار سازمانی • OD4')
    with st.form('sources'):
        posts = st.file_uploader('پست‌های سازمانی', type=['csv'])
        org = st.file_uploader('ساختار واحدها', type=['xlsx'])
        dims = st.file_uploader('ابعاد سازمانی', type=['xlsx'])
        submit = st.form_submit_button('نمایش داشبورد', type='primary')
    if submit:
        if not all([posts, org, dims]):
            st.warning('هر سه فایل را انتخاب کنید.')
        else:
            progress = st.progress(0)
            try:
                result = process(posts.getvalue(), org.getvalue(), dims.getvalue(),
                                 progress=lambda n, msg: progress.progress(n, text=msg))
                st.session_state.report = render(result, Path(posts.name).stem)
            except ValueError as error:
                st.error(str(error))
            except Exception:
                st.error('خواندن فایل‌ها ممکن نشد. قالب و محتوای ورودی را بررسی کنید.')
            else:
                st.rerun()
else:
    left, right = st.columns(2)
    if left.button('تغییر فایل‌ها'):
        del st.session_state.report
        st.rerun()
    right.download_button('دریافت گزارش آفلاین • استفاده داخلی',
                          st.session_state.report.encode('utf-8'), 'OD4-private.html', 'text/html', on_click='ignore')
    components.html(st.session_state.report, height=1050, scrolling=True)
