from pathlib import Path
import pandas as pd
from prepare_oulad import prepare_oulad
from case_log import add_case, list_cases, update_status


def test_small_official_format_preparation(tmp_path):
    source=tmp_path/'raw';source.mkdir()
    pd.DataFrame([
      {'code_module':'AAA','code_presentation':'2013J','id_student':1,'final_result':'Pass'},
      {'code_module':'AAA','code_presentation':'2013J','id_student':2,'final_result':'Fail'},
    ]).to_csv(source/'studentInfo.csv',index=False)
    pd.DataFrame([
      {'code_module':'AAA','code_presentation':'2013J','id_student':1,'date_registration':-20,'date_unregistration':None},
      {'code_module':'AAA','code_presentation':'2013J','id_student':2,'date_registration':-10,'date_unregistration':None},
    ]).to_csv(source/'studentRegistration.csv',index=False)
    pd.DataFrame([
      {'code_module':'AAA','code_presentation':'2013J','id_student':1,'date':1,'sum_click':3},
      {'code_module':'AAA','code_presentation':'2013J','id_student':1,'date':1,'sum_click':2},
      {'code_module':'AAA','code_presentation':'2013J','id_student':1,'date':2,'sum_click':5},
      {'code_module':'AAA','code_presentation':'2013J','id_student':1,'date':29,'sum_click':400},
      {'code_module':'AAA','code_presentation':'2013J','id_student':2,'date':-5,'sum_click':30},
    ]).to_csv(source/'studentVle.csv',index=False)
    dest=tmp_path/'out.csv'
    stats=prepare_oulad(source,dest,chunksize=2)
    frame=pd.read_csv(dest).set_index('id_student')
    assert stats['source_vle_rows']==5
    assert frame.loc[1,'vle_clicks_days_0_27']==10
    assert frame.loc[1,'vle_active_days_0_27']==2
    assert frame.loc[2,'vle_clicks_days_0_27']==0


def test_anonymous_support_log(tmp_path):
    db=tmp_path/'cases.sqlite3'
    case=add_case(db,'AAA','Priority',.72,'Study planning session')
    frame=list_cases(db)
    assert len(frame)==1
    assert frame.iloc[0]['case_id']==case
    assert update_status(db,case,'Closed')
    assert list_cases(db).iloc[0]['status']=='Closed'
