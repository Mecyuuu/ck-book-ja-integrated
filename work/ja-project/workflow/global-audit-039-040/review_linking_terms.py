import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / 'workflow/global-audit-039-040/input'
AGENT = '/root/review_039_040'


def load(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


source = {u['id']: u for u in load(ROOT / 'corpus/units.json')}
latest = load(INPUT / 'latest-translations.json')
glossary = load(INPUT / 'standards/glossary.json')
glossary_by_en = {t['en']: t for t in glossary['entries']}

reasons1 = {
    'knowledge management cycle': 'u0093-014は概念化・省察・行動という3種類の管理活動と循環性を明示し、図4.2の知識価値連鎖との相違を述べる。has_componentは活動の構成であり、型の継承ではない。',
    'agents / organizational roles': 'u0093-007/012とu0094-010/011は知識対象レベルの構成要素を別の図で組織内のロール／エージェントと表す。定義はこの章内の対応に限定しており適切。ただし、この項目自身は分析レベルではないためカテゴリを構成要素へ修正し、その所属関係を明示する。',
    'value chain': 'u0089-007は組織の活動が共同して顧客に評価される価値を生むと説明し、知識管理を支援活動に位置付ける。知識価値連鎖との関連を同一概念または型の継承へ強めない。',
    'information push': 'u0091-007のknowledge pullとの対比、情報過多の可能性、目的に沿う経験と専門知識の共有の必要性を確認。通信一般を常に有害とする定義にはしていない。',
    'ice-cream product development process': 'u0070-013は選定した重点領域を主要な業務プロセスと明記し、u0073-048はその中の実現可能性検討を扱う。業務プロセスの具体例というinstance_ofと、段階の包含を区別して採用。',
    'observation': 'u0113-007と図5.9で4引数とvalue/date/timeの3属性を確認。確定本文u0114-014および図ラベルu0114-011は「観察」であるため訳語を統一。観測値は関係の引数ではなく属性なので、has_componentをより明示的なhas_attributeへ修正する。',
    'observed value': 'u0113-007と図5.9のvalueはobservation関係の属性であり、observableという引数概念ではない。訳語「観測値」とattribute_ofを採用し、所有関係の名称のみ本文に合わせて「観察関係」とする。',
    'car-state': 'u0115-012および図5.11でcar-stateとcar-observableの別々の階層、status/observable属性、可視・不可視の下位型を確認。状態概念と観測項目概念を混同しない定義と関係を採用。',
    'boolean': 'u0109-026の標準値型と図5.11のobservable:boolean、true/falseの制限を照合。booleanを観測項目という概念や観測値の一例と混同していない。',
    'gas-dial': '図5.11の白抜き矢印はgas dialからcar observableへの下位型関係を示す。value属性はdial valueであり、部分全体関係ではない。空白・ハイフンの原表記差を保持する方針も確認。',
    'battery-dial': '図5.11とu0116-012/015でcar observableの下位型とvalue:dial-valueを確認。batteryという不可視状態の概念とは別の階層にある。',
    'fuse-inspection': '図5.11とu0116-018/023で観測項目の下位型、normal/brokenの値集合を確認。不可視状態のfuseとは別概念である。',
    'engine-behavior': '図5.11とu0116-021/024でvisible car stateの下位型であり、statusの値集合がnormal/does-not-start/stopsであることを確認。',
    'relation tuple': 'u0112-019の関係の具体的な引数とu0113-004のrelation tupleを一つの複雑なオブジェクトとする説明を確認。型としてのrelationそのものと具体的な組を区別した定義を採用。',
    'relation treated as an object': 'u0113-004は関係自身の属性と他の関係への参加を理由に実体化を導入し、u0114-015は結果を通常の概念と同様に扱うと説明する。実体化の結果という関係を採用。',
    'instantiation': 'u0108-007、u0109-024、u0120-011の型と具体的インスタンスの区別に基づく説明として採用。relation tupleをオブジェクトとして扱うreificationとは別の操作・観点である。',
}
reasons2 = {
    'user interface': 'u0105-012とu0312-009の利用者との接点を確認。u0326-005のAion interfaceはクラス内部を定義しないクラス定義としての用法であり、ソフトウェア内の契約とUIの用法を区別する定義は適切。',
    'domain type': 'u0200-004–007は領域スキーマに含まれる型をインスタンスの用途により情報型と知識型に分ける。has_categoryを採用し、形式的なクラス継承の主張へ置き換えない。',
    'case data': 'u0200-005/007は情報型のインスタンスをケースデータとし、知識モデルの一部ではないと明示する。知識ベースの内容をなす知識型のインスタンスとの区別も保持。',
    'knowledge-model validation': 'u0198-013は内部と外部の両方をvalidationに含める用法を示し、一部の人が内部をverificationと呼ぶと述べる。u0198-014–016に従い、整合性と要求された振る舞いの確認を含めた定義を採用。',
    'simulation through a mock-up system': 'u0199-034の最小限の実装固有コードと数時間・数日で行うシミュレーション、およびu0199-035–038の適合確認を照合。内部検証だけを指すと読めないよう、定義中の「検証方法」を「妥当性確認の方法」へ修正する。',
    'online protocol analysis': 'u0213-004/005は問題解決の記録と同時の解説を示し、解説者の違いでself-reportとshadowingの2種類を明示する。手法の分類としての上下位関係を採用。',
    'checking elicited knowledge': 'u0212-003の真偽・適用範囲の確認と、中間表現を教え返し必要なら修正するteach-backを確認。獲得活動そのものと結果確認の活動を区別して採用。',
    'expert typology': 'u0206-006は概略的な三分類と同一人物内での併存を明示する。確定本文と既存academic項目に合わせ学者型を学究型へ統一。これは知識のグループではなく専門家の分類枠組みなのでカテゴリも修正する。',
    'knowledge-elicitation method': 'u0208-008とu0209-003–009で自然／人為的という区分、五技法、最初の二つと残る三つの位置付けを確認。定義のレパートリー・グリッド表記を確定本文へ合わせる。',
    'Prolog implementation architecture': 'u0313-018/019とu0314-003–005は3層と追加の推論手法ライブラリを明示する。アーキテクチャの層と型階層は区別され、構成関係を採用する。',
    'Aion implementation architecture': 'u0323-063–066とu0324-015–017で4層と、領域非依存のタスク固有部分／応用領域固有部分への分離を確認。has_componentは層の構成を表す。',
    'inference implementation class': 'u0326-008/009および図12.11のInference [FrameAgent]を原画像で確認。機能概念としてのinferenceと、その実装クラスを区別する。カテゴリを既存frame agentと同じimplementation_classへ合わせる。',
    'task implementation class': '図12.10のTaskObject [FrameAgent]と図12.11のTask [TaskObject]を原画像で確認。項目が指すTaskを明示し、FrameAgentの間接的下位型であることを定義と関係の注記に残す。機能分解とクラス継承を区別し、カテゴリも実装クラスへ合わせる。',
}

changes = {
    'agents / organizational roles': {
        'conceptual_category': 'management_object_component',
        'relations': [
            {'type': 'related_to', 'target_en': 'agent'},
            {'type': 'distinct_from', 'target_en': 'knowledge role'},
            {'type': 'component_of', 'target_en': 'knowledge object level'},
        ],
    },
    'observation': {
        'ja': '観察',
        'definition_ja': '図5.9の医療事例では、観察を行うエージェント、患者、場所、観測項目の四つを引数にもち、観測値・日付・時刻を属性にもつ、実体化された関係。',
        'relations': [
            {'type': 'related_to', 'target_en': 'reification of a relation'},
            {'type': 'has_attribute', 'target_en': 'observed value'},
        ],
    },
    'observed value': {
        'definition_ja': '図5.9の観察関係が属性として保持する、実際に観察された値。観察対象の種類を示す観測項目とは区別する。',
    },
    'simulation through a mock-up system': {
        'definition_ja': '知識モデルの仕様と必要最小限の実装固有コードを読み込み、短時間でモデルの振る舞いを試せる環境を使う妥当性確認の方法。紙上でシナリオをたどる方法と対比される。',
    },
    'expert typology': {
        'definition_ja': '知識獲得における専門家の違いを捉えるため、第8章で示す概略的な分類。学究型・実務家型・サムライ型を区別するが、実際の専門家は複数の型の要素を併せ持ちうる。',
        'conceptual_category': 'expert_typology',
    },
    'knowledge-elicitation method': {
        'definition_ja': '専門家の専門知識を引き出すための手法。第8章では、専門家が自然に用いるような方法と、人為的な課題を設定する方法に大別し、面接・プロトコル分析・ラダリング・概念分類・レパートリー・グリッドを扱う。',
    },
    'inference implementation class': {'conceptual_category': 'implementation_class'},
    'task implementation class': {
        'definition_ja': '第12章のAion実装におけるTaskクラス。TaskObjectを直接の上位クラスとし、FrameAgentを間接の上位クラスにもつ。タスクの開始・終了や状態を扱う実装上のクラス継承であり、知識モデルのタスク分解とは別の関係である。',
        'conceptual_category': 'implementation_class',
    },
}
additional_ids = {
    'design element': ['u0171-030'],
    'component': ['u0166-023', 'u0166-024', 'u0167-003', 'u0171-030'],
    'parameter': ['u0167-003', 'u0171-030'],
    'unit': ['u0178-004', 'u0178-005', 'u0181-020'],
    'domain-specific conceptualization': ['u0191-008', 'u0191-009', 'u0192-003', 'u0192-004'],
    'method-specific conceptualization': ['u0191-008', 'u0191-010'],
}
additional_reasons = {
    'design element': 'u0171-030と図6.18の白抜き矢印がcomponentとparameterの上位型であると明示する。',
    'component': '組立体に対してはu0166-023の明示定義により部分、design elementに対してはu0171-030と図6.18により下位型であり、両関係を区別して採用。既存定義末尾の無条件な「下位型ではない」は別の定義修正案で限定する必要がある。',
    'parameter': 'u0171-030と図6.18が構成設計のスキーマにおけるdesign elementの下位型を示す。監視等でのparameter一般にこの型階層を外挿しない。',
    'unit': 'u0178-004/005とu0181-020、図6.24の白い菱形でjobが時間順のunitを集約することを確認。下位型関係ではなく構成部分の関係として採用。',
    'domain-specific conceptualization': 'u0191-008/009は領域スキーマに少なくとも二つの部分があると明示し、u0192-003/004は領域固有部分を特定タスク手法に依存させないと説明する。構成関係と対照関係を採用。',
    'method-specific conceptualization': 'u0191-008/010は領域スキーマの第2の部分として、特定問題を特定手法で解くために導入する構成要素を説明する。domain-specific conceptualizationの下位型とせず、部分と対照の関係を採用。',
}

for number in [1, 2]:
    name = 'root_glossary_linking_terms' + ('_2' if number == 2 else '') + '.json'
    target = 'review_global_linking_terms' + ('_2' if number == 2 else '') + '.json'
    proposal = load(INPUT / 'standards/proposals' / name)
    terms = []
    for original in proposal['terms']:
        term = copy.deepcopy(original)
        en = term['en']
        modified = []
        for field, after in changes.get(en, {}).items():
            assert term[field] != after
            term[field + '_before'] = copy.deepcopy(term[field])
            term[field] = copy.deepcopy(after)
            modified.append(field)
        if en == 'observation':
            term['source_unit_ids'] += ['u0114-011', 'u0114-012']
        if en == 'task implementation class':
            term['relation_scope_notes'] = [{'type': 'subtype_of', 'target_en': 'frame agent', 'scope': 'AionのTaskクラスについて、TaskObjectを介した間接的・推移的な下位型関係。'}]
        term.update({
            'decision': 'accept_with_revision' if modified else 'accept',
            'proposed_by': '/root',
            'reviewer': AGENT,
            'review_reason': (reasons1 if number == 1 else reasons2)[en],
            'modified_fields': modified,
            'translation_decision': 'revise_to_final_body_term' if 'ja' in modified else 'retain_proposed_ja',
            'definition_decision': 'revise_for_scope_or_consistency' if 'definition_ja' in modified else 'retain_proposed_definition',
            'relations_decision': 'revise_for_exact_semantic_relation' if 'relations' in modified else 'retain_proposed_relations',
            'category_decision': 'revise_for_conceptual_role' if 'conceptual_category' in modified else 'retain_proposed_category',
            'relations_checked': True,
            'independently_checked_source_ids': term['source_unit_ids'],
            'source_en_sha256': {uid: source[uid]['en_sha256'] for uid in term['source_unit_ids']},
        })
        terms.append(term)
    relation_reviews = []
    for item in proposal.get('additional_relation_proposals', []):
        item = copy.deepcopy(item)
        en = item['en']
        item.update({'decision': 'accept', 'status': 'independently_reviewed', 'proposed_by': '/root', 'reviewer': AGENT, 'review_reason': additional_reasons[en], 'source_unit_ids': additional_ids[en], 'source_en_sha256': {uid: source[uid]['en_sha256'] for uid in additional_ids[en]}, 'relations_checked': True, 'existing_relations': glossary_by_en[en].get('relations', []), 'base_glossary_sha256': sha(INPUT / 'standards/glossary.json')})
        relation_reviews.append(item)
    all_ids = sorted({uid for term in terms for uid in term['source_unit_ids']} | {uid for term in relation_reviews for uid in term['source_unit_ids']})
    base_paths = sorted({latest[uid]['base_path'] for uid in all_ids})
    review = {
        'agent': AGENT, 'status': 'independently_reviewed',
        'basis': '提案本文を全件読み、引用された凍結原文の各単位と固定済みの最上位段階訳へ戻って独立照合した。図の型階層・関係引数・属性・集約と、本文の区分を分けて審査した。',
        'proposal_path': 'standards/proposals/' + name,
        'proposal_hash': sha(INPUT / 'standards/proposals' / name),
        'base_glossary_path': 'standards/glossary.json',
        'base_glossary_hash': sha(INPUT / 'standards/glossary.json'),
        'input_snapshot': str(INPUT.relative_to(ROOT)),
        'source_unit_hashes': {uid: source[uid]['en_sha256'] for uid in all_ids},
        'base_translation_files_sha256': {path: sha(INPUT / path) for path in base_paths},
        'terms': terms,
        'additional_relation_reviews': relation_reviews,
        'read_evidence': {'proposal_chunk': '6f4637', 'source_chunks': ['f95398', '4d75f8', '7272a1'] if number == 1 else ['20ed8c', '963cc4'], 'source_units_read': all_ids},
        'visual_evidence': [{'pdf_page': page, 'image_path': str(Path('/workspace/scratch/9e35fba136f5/tmp/visual-verification/pdf') / f'page-{page:04d}.png'), 'finding': finding} for page, finding in (([(114, '図5.9の4引数とobservationのvalue/date/time属性。'), (116, '図5.11の2階層と可視・不可視状態、各値制約。'), (171, '図6.18のdesign elementへの白抜き矢印とcomponentの集約。'), (181, '図6.24のjobからunitへの集約。')]) if number == 1 else [(325, '図12.10のTaskObject [FrameAgent]。'), (327, '図12.11のInference [FrameAgent]とTask [TaskObject]。')])],
        'summary': {'reviewed_terms': len(terms), 'accepted_terms': len(terms), 'revised_terms': sum(bool(t['modified_fields']) for t in terms), 'ja_retained': sum('ja' not in t['modified_fields'] for t in terms), 'definitions_retained': sum('definition_ja' not in t['modified_fields'] for t in terms), 'additional_relation_records_reviewed': len(relation_reviews), 'additional_relation_edges_reviewed': sum(len(t['relations']) for t in relation_reviews), 'unresolved_count': 0},
        'third_party_reproofread_required': True,
        'unresolved': [],
        'completed_at': datetime.now(timezone.utc).isoformat(),
    }
    save(ROOT / 'standards/proposals' / target, review)
    print(target, json.dumps(review['summary'], ensure_ascii=False))

state_path = ROOT / 'workflow/global-audit-039-040/state.json'
state = load(state_path)
state['new_definition_source_read_evidence'] = [
    {'proposal': 'root_glossary_linking_terms.json', 'cited_unit_count': 33, 'source_chunk': 'f95398'},
    {'proposal': 'root_glossary_linking_terms_2.json', 'terms': '1–7', 'cited_unit_count': 20, 'source_chunk': '20ed8c'},
    {'proposal': 'root_glossary_linking_terms_2.json', 'terms': '8–13', 'cited_unit_count': 32, 'source_chunk': '963cc4'},
    {'additional_relations': 6, 'source_chunks': ['4d75f8', '7272a1'], 'source_ids': sorted({uid for ids in additional_ids.values() for uid in ids})},
]
state['findings'].append({'type': 'existing_glossary_definition', 'en': 'component', 'issue': '下位型ではないという末尾の否定は、assemblyとの関係に限定する必要がある。design elementに対しては下位型である。', 'source_ids': ['u0166-023', 'u0171-030'], 'pending_proposal': True})
save(state_path, state)
