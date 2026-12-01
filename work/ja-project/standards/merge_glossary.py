#!/usr/bin/env python3
"""Consolidate independently reviewed definitions without changing their wording."""
from pathlib import Path
import copy,hashlib,json,re

HERE=Path(__file__).resolve().parent
ALIASES={
 'diagnosis task':'diagnosis','observable (domain concept)':'observable',
 'manifestation-rule':'manifestation rule','state-dependency':'state dependency',
 'subtype specialization':'specialization','invisible-car-state':'invisible car state',
 'knowledge assets':'knowledge asset','business processes':'business process',
}
RELATIONS={
 'transforms_from':'変換元','transforms_to':'変換先','activity_in':'活動を含む過程',
 'describes':'記述する対象','managed_by':'管理する側','acts_on':'働きかける対象',
 'analogy_with':'類推の対象','related_to':'関連する概念','supports':'支える活動',
 'paired_with_in_example':'この事例で組になる推論','functional_component_of':'機能の一部として属する',
 'argument_of':'引数として参加する関係','attribute_of':'属性の所有者','value_type':'値型',
 'homograph_of':'同じ綴りの別概念','supertype_of':'下位の型','distinct_hierarchy_from':'別の型階層',
 'expression_type_for_consequent':'後件の式で使うルール型','expression_type_for_antecedent':'前件の式で使うルール型',
 'applies_to':'適用対象','results_in':'結果として得る概念',
 'antecedent_expression_type':'前件の式の対象型','consequent_expression_type':'後件の式の対象型',
}
CATEGORIES={
 'analytic_task_type':'分析型タスク','synthetic_task_type':'合成型タスク',
 'transfer_function_type':'伝達関数の種類','assessment_construct':'評価の構成概念',
 'communication_construct':'通信の構成概念','knowledge_form':'知識の形態',
 'knowledge_conversion_mode':'知識変換の様式','knowledge_management_activity':'知識管理の活動',
 'management_analysis_level':'知識管理における分析レベル',
 'knowledge_management_framework':'知識管理の枠組み','knowledge_management_orientation':'知識管理の方向付け',
 'technical_term':'技術用語','dynamic_role':'動的ロール',
}

def main():
    glossary=json.loads((HERE/'glossary-base-v1.1.json').read_text())
    entries=glossary['entries'];by_name={x['en'].casefold():x for x in entries};by_id={x['id'] for x in entries}
    provenance=[];conflicts=[]
    for file in sorted((HERE/'proposals').glob('review_*_terms.json')):
        review=json.loads(file.read_text())
        if review.get('status')!='independently_reviewed':raise ValueError('Unapproved terminology file '+str(file))
        digest=hashlib.sha256(file.read_bytes()).hexdigest();provenance.append({'file':file.name,'sha256':digest,'reviewer':review['agent'],'count':len(review['terms'])})
        for source in review['terms']:
            if not str(source.get('decision','accept')).startswith('accept'):continue
            term=copy.deepcopy(source);name=term['en'].casefold()
            if name in by_name:
                existing=by_name[name]
                if term['ja']!=existing['ja']:
                    conflicts.append({'en':term['en'],'file':file.name,'existing_ja':existing['ja'],'proposed_ja':term['ja']})
                    continue
                if term['definition_ja']!=existing['definition_ja']:
                    existing.setdefault('contextual_definitions',[]).append({
                        'definition_ja':term['definition_ja'],
                        'source_pdf_pages':term.get('source_pdf_pages',[]),
                        'source_unit_ids':term.get('source_unit_ids',[]),
                        'review_provenance':{'file':file.name,'sha256':digest,'reviewer':review['agent']},
                    })
                for relation in term.get('relations',[]):
                    target=relation.pop('target',None) or relation.get('target_en')
                    relation['target_en']=ALIASES.get(target,target)
                    if relation not in existing.setdefault('relations',[]):existing['relations'].append(relation)
                existing['source_pdf_pages']=sorted(set(existing.get('source_pdf_pages',[])+term.get('source_pdf_pages',[])))
                continue
            identifier=re.sub(r'[^a-z0-9]+','_',name).strip('_')
            if identifier in by_id:raise ValueError('Duplicate glossary id '+identifier)
            term['id']=identifier;term.setdefault('conceptual_category','technical_term');term.setdefault('relations',[])
            for relation in term['relations']:
                target=relation.pop('target',None) or relation.get('target_en')
                relation['target_en']=ALIASES.get(target,target)
                if target!=relation['target_en']:relation['source_target_en']=target
            term.setdefault('alternatives',[]);term.setdefault('rejected',[])
            term.setdefault('protected_identifier',False)
            term.setdefault('identifier_policy','自然言語の説明では文脈に沿って訳し、コード・形式構文中の識別子は原綴りを保持する。')
            term['review_provenance']={'file':file.name,'sha256':digest,'reviewer':review['agent']}
            entries.append(term);by_name[name]=term;by_id.add(identifier)
    if conflicts:raise ValueError('Conflicting reviewed definitions: '+json.dumps(conflicts,ensure_ascii=False))
    glossary['version']='1.2';glossary['editorial_status']='Base standard plus independently reviewed contextual definitions; final global audit pending.'
    glossary['review_sources']=provenance;glossary['relation_target_aliases']=ALIASES
    glossary['relationship_labels']=RELATIONS;glossary['category_labels']=CATEGORIES
    missing=[]
    for term in entries:
        for relation in term.get('relations',[]):
            if relation.get('target_en','').casefold() not in by_name:missing.append({'en':term['en'],**relation})
    (HERE/'glossary.json').write_text(json.dumps(glossary,ensure_ascii=False,indent=2))
    (HERE/'glossary-compact.tsv').write_text('en\tja\tcategory\tnote\n'+''.join('\t'.join(str(term[k]).replace('\t',' ').replace('\n',' ') for k in ['en','ja','conceptual_category','definition_ja'])+'\n' for term in entries))
    report={'entries':len(entries),'reviewed_addition_files':provenance,'unresolved_relation_targets':missing,'conflicts':conflicts}
    (HERE.parent/'reports/glossary-merge.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps({'entries':len(entries),'reviewed_additions':len(entries)-244,'unresolved_relations':len(missing)},ensure_ascii=False))

if __name__=='__main__':main()
