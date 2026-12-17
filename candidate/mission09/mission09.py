"""Synthetic-first structural checks, never license or distribute data."""
from support import *
import copy

def jsonl(rows):
    return b''.join(canonical(r)+b'\n' for r in rows)
def parse_jsonl(raw):
    try:return [strict_load(x) for x in raw.splitlines() if x.strip()]
    except ContractError as e:
        if e.code=='NONFINITE_VALUE_REJECTED':raise ContractError('E_JSON_NONFINITE_NUMBER') from e
        raise
def check_splits(s,n,ordered=False):
    if s is None:return
    if ordered:
        require(s.get('strategy')=='chronological_ordered' and s.get('ordering_field'),'E_TEMPORAL_LEAKAGE_VIOLATION')
    indexes=[]
    for p in s['partitions']:
        ix=p['indices'];require(p['count']==len(ix) and all(type(i) is int and 0<=i<n for i in ix),'E_SPLIT_OVERLAP_OR_COVERAGE_ERROR')
        indexes+=ix
    require(len(indexes)==len(set(indexes))==n,'E_SPLIT_OVERLAP_OR_COVERAGE_ERROR')
    if ordered:
        require(indexes==sorted(indexes),'E_TEMPORAL_LEAKAGE_VIOLATION')
def check_duplicates(rows,policy):
    if policy=='forbid_exact_duplicates':
        require(len({canonical(r) for r in rows})==len(rows),'E_DUPLICATE_RECORD_DETECTED')
def check_version(old,new):
    if (old['dataset_id'],old['dataset_version'])==(new['dataset_id'],new['dataset_version']):
        require(old['checksum_sha256']==new['checksum_sha256'],'E_VERSION_IMMUTABILITY_VIOLATION')
def check_manifest(m,rows=None):
    # Policy guards precede generic structural errors for actionable diagnostics.
    rights=m.get('rights',{});privacy=m.get('privacy',{});prov=m.get('provenance',{})
    if rights:require(rights.get('license')=='NOASSERTION' and rights.get('redistribution_allowed') is False,'E_RIGHTS_UNVERIFIED_OR_PREMATURE_LICENSE')
    if privacy:require(not privacy.get('contains_personal_data') and not privacy.get('contains_biometric_or_clinical_data') and privacy.get('classification') not in ('restricted_personal_prohibited','clinical_prohibited'),'E_PRIVACY_POLICY_PROHIBITED')
    if prov.get('generation_method')=='deterministic_prng':
        require(issha(prov.get('source_revision'),40) and type(prov.get('random_seed')) is int,'E_PROVENANCE_INCOMPLETE')
    try:schema_validate(m)
    except ContractError as e:raise ContractError('E_MANIFEST_SCHEMA_VIOLATION',str(e)) from e
    fields=m['schema']['fields'];names=[f['name'] for f in fields]
    require(len(names)==len(set(names)),'E_RECORD_SCHEMA_MISMATCH')
    for f in fields:
        require(not (f['unit_system']=='SI' and (f['unit']=='sim_unit' or f['unit'].startswith('unit:'))),'E_UNIT_INVALID_OR_MISMATCH')
    d=m['distribution']
    if not d['bytes_hosted']:
        require(rows is None and not rights['redistribution_allowed'],'E_RIGHTS_UNVERIFIED_OR_PREMATURE_LICENSE')
        return {'status':'PASS_STRUCTURE_ONLY','exit_code':0,'bytes_hosted':False,'redistribution_allowed':False}
    require(rows is not None and len(rows)<=100000,'E_ROW_COUNT_OR_SHAPE_MISMATCH')
    require(len(rows)==m['row_count']==m['shape']['rows'] and len(names)==m['shape']['columns'],'E_ROW_COUNT_OR_SHAPE_MISMATCH')
    pytypes={'integer':(int,),'number':(int,float),'string':(str,),'boolean':(bool,),'object':(dict,),'array':(list,)}
    for row in rows:
        require(set(row)==set(names),'E_RECORD_SCHEMA_MISMATCH')
        for f in fields:
            v=row[f['name']]
            if v is None:
                require(f['nullable'] and m['missing_value_policy']['mode']!='forbid','E_MISSING_VALUE_POLICY_VIOLATION');continue
            require(type(v) in pytypes.get(f['type'],()),'E_RECORD_TYPE_OR_CONSTRAINT_MISMATCH')
            finite(v);c=f.get('constraints',{})
            if type(v) in (int,float):
                require(c.get('minimum',v)<=v<=c.get('maximum',v),'E_RECORD_TYPE_OR_CONSTRAINT_MISMATCH')
    check_duplicates(rows,m['quality']['duplicate_policy'])
    pk=m['schema'].get('primary_key') or []
    if pk:require(len({canonical([r[k] for k in pk]) for r in rows})==len(rows),'E_DUPLICATE_RECORD_DETECTED')
    check_splits(m.get('splits'),len(rows),m['schema']['record_structure']=='time_series')
    b=jsonl(rows);h=digest(b)
    require(h==d['checksum']['digest'] and len(b)==d['byte_length'],'E_CHECKSUM_MISMATCH')
    return {'status':'PASS_STRUCTURE_ONLY','exit_code':0,'computed_sha256':h,'computed_byte_length':len(b),'verified_rows':len(rows)}
