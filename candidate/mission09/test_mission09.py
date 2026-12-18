from test_support import *
from mission09 import *
import copy
BASE=CASES[0]['input']['manifest'];ROWS=CASES[0]['input']['canonical_jsonl_records']
def check(c):
    i=c['input'];e=c.get('expected',c.get('expected_error'));n=int(c['id'][-2:]);m=copy.deepcopy(BASE);rows=copy.deepcopy(ROWS)
    if n in (1,18):
        subset(check_manifest(i['manifest'],i.get('canonical_jsonl_records')),e);return
    if n==9:
        p=i['provenance'];q=anchor('quantum','measurement')['simulate_measurement_shots'];a=q(**p['generator_parameters'],seed=p['random_seed']);assert a==q(**p['generator_parameters'],seed=p['random_seed']);assert a['counts']==[x['count'] for x in i['canonical_jsonl_records']];assert a['empirical_frequencies']==[x['empirical_frequency'] for x in i['canonical_jsonl_records']];b=jsonl(i['canonical_jsonl_records']);subset({'status':'PASS_STRUCTURE_ONLY','exit_code':0,'computed_sha256':digest(b),'computed_byte_length':len(b),'sum_counts':sum(x['count'] for x in i['canonical_jsonl_records']),'sum_empirical_frequencies':sum(x['empirical_frequency'] for x in i['canonical_jsonl_records'])},e);return
    code=e['error_code']
    if n==2:
        for k in e['missing_fields']:m.pop(k)
    elif n in (3,4,7):rows[0]=i['record_override']
    elif n==5:
        f=i['field_unit_override'];next(x for x in m['schema']['fields'] if x['name']==f['name']).update(f)
    elif n==6:m.update(row_count=i['declared_row_count'],shape=i['declared_shape'])
    elif n==8:expect_error(code,parse_jsonl,i['raw_payload_utf8']);return
    elif n==10:rows[0]=i['tampered_record_index_0']
    elif n==11:expect_error(code,check_splits,i['splits'],i['row_count']);return
    elif n==12:expect_error(code,check_duplicates,i['canonical_jsonl_records'],i['duplicate_policy']);return
    elif n==13:m['provenance'].update(i['provenance_override'])
    elif n==14:m['rights']=i['rights_override']
    elif n==15:m['privacy']=i['privacy_override']
    elif n==16:expect_error(code,check_version,i['existing_registry_record'],i['candidate_manifest_record']);return
    elif n==17:expect_error(code,check_splits,i['splits'],len(rows),True);return
    if n==7:m['missing_value_policy']=i['missing_value_policy']
    expect_error(code,check_manifest,m,rows)
class Acceptance(unittest.TestCase):pass
install(Acceptance,check)
