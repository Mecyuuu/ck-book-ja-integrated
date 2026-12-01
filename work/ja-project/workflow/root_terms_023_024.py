import json
from pathlib import Path
P=Path(__file__).resolve().parents[1]
terms=[]
def add(en,ja,definition,ids,category='technical_term',relations=()):
 terms.append(dict(en=en,ja=ja,definition_ja=definition,source_unit_ids=ids,source_pdf_pages=sorted({int(i[1:5]) for i in ids}),conceptual_category=category,relations=[dict(type=a,target_en=b) for a,b in relations]))
add('application assessment','申請の評価','住宅割当て事例において、申請者の資格と、申請者の事情に対する住宅の適合性を規準に照らして評価するタスク。住宅を優先順位に従って割り当てるタスクとは区別する。',['u0265-014','u0266-017','u0270-010'],relations=[('instance_of','assessment')])
add('urgency handler','緊急案件の処理担当者','住宅割当て事例で新設する人間の職務ロール。タスク知識・推論の入出力を記述する知識ロールとは別の概念である。',['u0271-006'],category='case_role',relations=[('related_to','agent model')])
add('norm value','規準の値','規準に照らした照合の結果を表すロール。住宅割当て事例ではnormとnorm-valueがともに領域型residence-criterionへ対応付けられるため、領域型が等しいこととロールが等しいことを区別する。',['u0273-017','u0283-008','u0283-009','u0283-010','u0283-011'],category='knowledge_role',relations=[('related_to','norm'),('related_to','match')])
add('nominal','名義型','値リストの値の間に順序を仮定しない値型の区分。household-type-valueが例である。形式記法のTYPE欄ではNOMINALを保持する。',['u0273-023','u0273-024'],category='value_type_class',relations=[('distinct_from','ordinal')])
add('ordinal','順序型','値リストの値の間に順序が存在する値型の区分。age-categoryが例である。形式記法のTYPE欄ではORDINALを保持する。',['u0273-024'],category='value_type_class',relations=[('distinct_from','nominal')])
add('household type','世帯型','住宅割当て事例で申請者について記述する属性。単身世帯と複数人世帯の値を区別する。コードのhousehold-typeを保持する。',['u0273-023','u0274-006','u0281-004'],category='case_attribute',relations=[('attribute_of','applicant')])
add('household size','世帯人数','住宅割当て事例で申請者について記述する世帯の人数。世帯型とは別の属性である。コードのhousehold-sizeを保持する。',['u0274-006'],category='case_attribute',relations=[('attribute_of','applicant'),('distinct_from','household type')])
add('age category','年齢カテゴリ','住宅割当て事例において年齢の区分を表す属性。値に順序がある型の例として挙げられる。コードのage-categoryを保持する。',['u0273-024','u0274-006'],category='case_attribute',relations=[('attribute_of','applicant')])
add('starter','新規入居者','住宅割当て事例のapplicant-typeに列挙される値の一つ。図10.6ではexisting-residentと対に置かれる。原書のこの箇所にない具体的な法的資格条件までは定義しない。',['u0274-006'],category='case_enumerated_value',relations=[('distinct_from','existing resident')])
add('existing resident','既存居住者','住宅割当て事例のapplicant-typeに列挙される値の一つ。原記法はexisting-residentであり、starterと区別される。',['u0274-006'],category='case_enumerated_value',relations=[('distinct_from','starter')])
add('starter residence','新規入居者向け住宅','住宅割当て事例のresidence.categoryに列挙される値starter-residenceの訳。具体的な適格条件はこの列挙だけから補わない。',['u0274-005'],category='case_enumerated_value',relations=[('distinct_from','followup residence')])
add('followup residence','住み替え向け住宅','住宅割当て事例のresidence.categoryに列挙される値followup-residenceの訳。starter-residenceと対になる区分として扱い、原書にない資格条件を補わない。',['u0274-005'],category='case_enumerated_value',relations=[('distinct_from','starter residence')])
add('order application assessment','申請評価の命令','住宅割当て事例の通信モデルで申請を受け付けた後に有効となるトランザクション。システムを評価中の状態へ移す。原識別子ORDER APPLICATION ASSESSMENTを保持する。',['u0285-016','u0286-006','u0286-017'],category='case_transaction',relations=[('instance_of','transaction')])
(P/'standards/proposals/draft_023_024_terms.json').write_text(json.dumps(terms,ensure_ascii=False,indent=2))
print(len(terms),'term proposals saved')
