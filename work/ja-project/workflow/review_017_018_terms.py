import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AGENT = '/root/review_017_018'


def read(path):
    return json.loads((ROOT / path).read_text())


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def save(path, value):
    (ROOT / path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def rel(kind, target):
    return {'type': kind, 'target_en': target}


DETAILS = {
    'provisional inference structure': {
        'conceptual_category': 'inference_structure_representation',
        'source_unit_ids': ['u0194-014', 'u0194-015'],
        'relations': [rel('provisional_form_of', 'inference structure')],
        'review_reason': 'タスクか推論かを未確定の機能を含む暫定図という本文および図7.3に一致する。角丸箱は未確定機能を表し、タスクと判断される場合にタスク手法で分解する。図内の選択はすでに推論として描かれるため、図のすべての要素が未確定であるとは解釈しない。',
    },
    'interpretation model': {
        'conceptual_category': 'task_template_alias',
        'source_unit_ids': ['u0194-016', 'u0214-007'],
        'relations': [rel('alias_of', 'task template'), rel('can_be_used_as', 'coding scheme')],
        'definition_ja': '専門家のプロトコル等を解釈・分類する枠組みとして使われる、タスクテンプレートの別称。プロトコル中の推論、タスク、知識ロールを特定する符号化方式の役割を果たしうる。',
        'review_reason': 'PDF194では専門家の各推論ステップをタスクまたは推論として解釈し、PDF214では推論・タスク開始・知識ロールの使用箇所を符号化する。推論ステップだけに定義を狭めず、タスクテンプレートの別称であることを保持した。別のモデルカテゴリやタスクテンプレートの下位型ではない。',
        'related_proposal': 'standards/proposals/review_015_016_terms.json: interpretation model（PDF183の定義と同じ概念・訳語）',
    },
    'information type': {
        'conceptual_category': 'domain_type_category',
        'source_unit_ids': ['u0200-004', 'u0200-005', 'u0200-007'],
        'relations': [rel('grouped_under', 'domain type'), rel('defined_in', 'domain schema'), rel('instances_form', 'case data'), rel('distinct_from', 'knowledge type')],
        'review_reason': '領域スキーマに含まれる型のうち、そのインスタンスが個別ケースを構成するものという定義に一致する。知識モデルから除かれるのは情報型そのものではなくそのデータインスタンスである。原文のneverという限定も定義で保持している。',
    },
    'knowledge type': {
        'conceptual_category': 'domain_type_category',
        'source_unit_ids': ['u0200-004', 'u0200-006', 'u0200-007', 'u0200-013'],
        'relations': [rel('grouped_under', 'domain type'), rel('defined_in', 'domain schema'), rel('instances_form', 'knowledge base'), rel('distinct_from', 'information type')],
        'review_reason': 'インスタンスが知識ベースの内容を構成する領域型という定義に一致する。型はスキーマで定義され、具体的な知識はそのインスタンスである。知識型自体を知識ベースのインスタンス集合と同一視しない。',
    },
    'paper-based simulation': {
        'conceptual_category': 'knowledge_model_validation_technique',
        'source_unit_ids': ['u0198-016', 'u0198-017', 'u0199-032', 'u0199-033', 'u0202-018'],
        'relations': [rel('used_for', 'knowledge-model validation'), rel('contrasts_with', 'simulation through a mock-up system')],
        'review_reason': '事前定義したシナリオを知識モデルの構成要素でたどる方法という本文と表7.1に一致する。三列は推奨される記録形式であり必須の形式とまでは規定されない。領域での出来事・モデルの動作・説明という列の区別を確認した。',
    },
    'self-report': {
        'conceptual_category': 'protocol_data_elicitation_technique',
        'source_unit_ids': ['u0194-017', 'u0195-003', 'u0213-005', 'u0213-006', 'u0215-004', 'u0215-010'],
        'relations': [rel('used_for', 'protocol analysis'), rel('contrasts_with', 'shadowing')],
        'review_reason': 'タスクを遂行した専門家自身が言葉で説明する方法であり、同時進行の発話思考だけでなく、オフライン型の回顧的自己報告も明示される。原提案は両方を含めており適切である。別の専門家による解説とは区別する。',
    },
    'shadowing': {
        'conceptual_category': 'online_protocol_data_elicitation_technique',
        'source_unit_ids': ['u0213-005', 'u0215-004', 'u0215-009'],
        'relations': [rel('grouped_under', 'online protocol analysis'), rel('contrasts_with', 'self-report')],
        'review_reason': '実際にタスクを行う人とは別の専門家が、その行動を同時に逐次解説するという定義に一致する。オンラインは同時進行を意味し、ネットワーク接続の意味ではない。後から行う回顧的な他者報告と同一視しない。',
    },
    'coding scheme': {
        'conceptual_category': 'protocol_analysis_classification_scheme',
        'source_unit_ids': ['u0214-007'],
        'relations': [rel('used_for', 'protocol analysis'), rel('can_be_realized_by', 'task template')],
        'review_reason': 'あらかじめ定義した行動および／または概念を使ってテキスト断片を分類する集合という定義に一致する。タスクテンプレートはその役割を果たしうるが、すべての符号化方式がタスクテンプレートだとは述べていない。通信や文字コードの符号化と混同しない。',
    },
    'structured interview': {
        'conceptual_category': 'interview_variant',
        'source_unit_ids': ['u0200-010', 'u0209-011', 'u0209-014', 'u0210-027', 'u0210-028', 'u0210-031', 'u0210-032', 'u0210-033', 'u0211-003', 'u0212-009'],
        'relations': [rel('variant_of', 'interview'), rel('contrasts_with', 'unstructured interview'), rel('uses', 'probe')],
        'review_reason': '知識技術者が計画・主導する形式を定めた面接という定義に一致する。本章の実施法は一般的なルールとその適用範囲を掘り下げ質問で引き出すものであり、構造化面接一般の必須条件にこの一つの実施法を押し広げていない。',
    },
    'unstructured interview': {
        'conceptual_category': 'interview_variant',
        'source_unit_ids': ['u0209-011', 'u0209-012', 'u0209-013', 'u0212-009', 'u0212-010', 'u0215-008'],
        'relations': [rel('variant_of', 'interview'), rel('contrasts_with', 'structured interview')],
        'review_reason': '少なくとも詳細な議題をどちらの参加者も定めず、進行の自由度が高いという定義に一致する。面接に目標がないという意味ではない。構造化面接と対比される面接形態であり、知識型の階層ではない。',
    },
    'probe': {
        'conceptual_category': 'structured_interview_question',
        'source_unit_ids': ['u0210-003', 'u0210-007', 'u0210-010', 'u0210-013', 'u0210-016', 'u0210-019', 'u0210-023', 'u0210-026', 'u0210-033', 'u0211-003'],
        'relations': [rel('used_in', 'structured interview'), rel('distinct_from', 'rule')],
        'review_reason': '特定の機能を持つ所定の質問であることを表8.1のP1–P6で確認した。ルール化・詳細化・適用範囲・代替案・条件否定・対話継続が含まれる。質問そのものと、質問によって引き出されるルールは別物である。',
    },
    'teach-back': {
        'conceptual_category': 'knowledge_elicitation_feedback_technique',
        'source_unit_ids': ['u0212-003'],
        'relations': [rel('used_for', 'checking elicited knowledge')],
        'review_reason': '獲得した知識の中間表現を専門家に教え返し、本人が確認し、必要なら修正するという手順に一致する。単に以前の回答を読み上げることだけに限定せず、中間表現の作成を保持している。',
    },
    'concept sorting': {
        'conceptual_category': 'knowledge_elicitation_technique',
        'source_unit_ids': ['u0204-005', 'u0209-007', 'u0209-009', 'u0213-008', 'u0216-012', 'u0217-003', 'u0217-004', 'u0217-005'],
        'relations': [rel('grouped_under', 'contrived method'), rel('uses_in_simplest_form', 'card sorting'), rel('distinct_from', 'sort')],
        'review_reason': '固定した概念集合の関係を専門家がどのように捉えるかを明らかにする技法という定義に一致する。カードを使う最も単純な形式は次packet冒頭の原文とdraftまで確認した。推論カタログのsort（要素を順序付ける整列推論）と同一視しない。',
        'additional_source_pdf_pages': [217],
    },
    'academic': {
        'conceptual_category': 'expert_typology_category',
        'source_unit_ids': ['u0206-006', 'u0206-009', 'u0207-004', 'u0207-005'],
        'relations': [rel('grouped_under', 'expert typology'), rel('contrasts_with', 'practitioner'), rel('contrasts_with', 'samurai')],
        'definition_ja': '領域の論理的構造、法則や振る舞いの一般化、理論的理解を重視する専門家の類型。説明や教育を役割の一部とする場合があるが、日常の問題解決から離れている場合もある。',
        'review_reason': '原文は説明や教育が役割の一部となる場合があると述べ、教育・説明の技能に習熟しているとまでは断定しないため、その部分を修正した。学究型の一般化の対象は法則だけでなく振る舞いも含む。三類型は同一人物の中に併存しうる。',
    },
    'practitioner': {
        'conceptual_category': 'expert_typology_category',
        'source_unit_ids': ['u0206-006', 'u0206-010', 'u0207-004', 'u0207-005'],
        'relations': [rel('grouped_under', 'expert typology'), rel('contrasts_with', 'academic'), rel('contrasts_with', 'samurai')],
        'review_reason': '日常の問題事例を解き、与えられた制約・資源の限界内で機能する決定を求める類型という定義に一致する。理論的知識が必ず欠けているとまでは定義せず、ヒューリスティックが支配的となる傾向を扱う。実際の専門家は他類型の要素も併せ持ちうる。',
    },
    'samurai': {
        'conceptual_category': 'expert_typology_category',
        'source_unit_ids': ['u0206-006', 'u0207-003', 'u0207-004', 'u0207-005'],
        'relations': [rel('grouped_under', 'expert typology'), rel('contrasts_with', 'academic'), rel('contrasts_with', 'practitioner')],
        'review_reason': '行動の遂行、実践による訓練、自動的反応、技能の実演という本文の特徴に一致する。歴史上の身分の説明ではなく著者独自の専門家類型である。三類型の要素は同一人物に併存しうる。原提案は言語化できないという原文にない否定を定義へ加えていない。',
        'source_note': 'u0207-003のSamurai usually explicate their knowledge verbally.は原PDFでも肯定形。周辺との緊張関係を理由に否定形へ訂正しない。本文の既存notesを保持した。',
    },
    'natural method': {
        'conceptual_category': 'knowledge_elicitation_method_category',
        'source_unit_ids': ['u0208-008', 'u0209-003', 'u0209-004', 'u0209-005', 'u0209-009'],
        'relations': [rel('grouped_under', 'knowledge-elicitation method'), rel('contrasts_with', 'contrived method'), rel('includes', 'interview'), rel('includes', 'protocol analysis')],
        'review_reason': '専門家が知識を表現・実演するときに非公式にも採用しうる方法という定義に一致する。本章では面接とプロトコル分析がこの側に分類される。構造化面接が形式を持つことと、ここでの自然／人為的な手法という区分は別の観点である。',
    },
    'contrived method': {
        'conceptual_category': 'knowledge_elicitation_method_category',
        'source_unit_ids': ['u0208-008', 'u0208-009', 'u0209-006', 'u0209-007', 'u0209-008', 'u0209-009', 'u0216-007'],
        'additional_source_pdf_pages': [216],
        'relations': [rel('grouped_under', 'knowledge-elicitation method'), rel('contrasts_with', 'natural method'), rel('includes', 'laddering'), rel('includes', 'concept sorting'), rel('includes', 'repertory grid')],
        'review_reason': '専門家に通常なじみのない、人為的な課題を通して知識を引き出す方法という定義に一致する。ラダリング・概念分類・レパートリー・グリッドの三つの列挙を確認した。人為的であることは獲得成果の劣位を意味しない。',
    },
}

proposal_path = 'standards/proposals/draft_017_018_terms.json'
proposal = read(proposal_path)
assert len(proposal) == 18
assert {t['en'] for t in proposal} == set(DETAILS)
terms = []
for original in proposal:
    term = copy.deepcopy(original)
    detail = copy.deepcopy(DETAILS[term['en']])
    revised_definition = detail.pop('definition_ja', None)
    if revised_definition is not None and revised_definition != term['definition_ja']:
        term['original_definition_ja'] = term['definition_ja']
        term['definition_ja'] = revised_definition
        term['decision'] = 'accept_with_definition_revision'
    else:
        term['decision'] = 'accept'
    term['translation_decision'] = 'retain_draft_ja'
    term['source_pdf_pages'] = sorted(set(term['source_pdf_pages'] + detail.pop('additional_source_pdf_pages', [])))
    term.update(detail)
    terms.append(term)

source_units = {}
for packet in ['pp193-204', 'pp205-216', 'pp217-228']:
    data = read(f'corpus/packets/pages-{packet[2:]}-compact.json')
    source_units.update({u['id']: u for u in data['units']})
for term in terms:
    for uid in term['source_unit_ids']:
        assert uid in source_units, (term['en'], uid)
        assert source_units[uid]['page'] in term['source_pdf_pages'], (term['en'], uid)

review = {
    'agent': AGENT, 'status': 'independently_reviewed',
    'basis': '凍結されたPDF193–216のcompact原文と全358翻訳単位を全件実読照合。図7.2・7.3、表7.1・7.2・8.1、PDF207の肯定文を原PDF画像でも独立確認。概念分類の最も単純な形式は隣接packetのPDF217冒頭の原文とdraftで確認した。',
    'proposal_hash': digest(proposal_path),
    'source_hashes': {packet: digest(f'corpus/packets/pages-{packet[2:]}-compact.json') for packet in ['pp193-204', 'pp205-216']},
    'boundary_context': {
        'path': 'workflow/context/pp205-216.json',
        'hash': digest('workflow/context/pp205-216.json'),
        'source_unit_ids': ['u0217-003', 'u0217-004', 'u0217-005'],
    },
    'terms': terms,
    'summary': {
        'proposed_terms': 18, 'accepted_terms': 18, 'rejected_terms': 0,
        'ja_changes': 0,
        'definition_revisions': sum(t['decision'] == 'accept_with_definition_revision' for t in terms),
        'conceptual_relations_reviewed': 18,
        'existing_glossary_changed': False,
    },
    'contextual_decisions': [
        '情報型と知識型は領域スキーマ内の型の区分であり、インスタンスが属するケースデータ／知識ベースの違いで区別する。スキーマ・型・インスタンスを同一視しない。',
        '解釈モデルはタスクテンプレートの別称であり、モデル体系に別の側面モデルや下位型を新設する名称ではない。PDF183の既存提案と統合できる。',
        'オンライン／オフラインのプロトコル分析は解説の時間関係を表す。自己報告には同時進行と回顧の両方があり、シャドーイングは別の専門家による同時進行の解説である。',
        '学究型・実務家型・サムライ型は対比される類型であるが、実際の専門家は三つの要素を併せ持ちうる。排他的な型の継承階層として扱わない。',
        '概念分類は知識獲得技法であり、推論カタログの整列推論sortとは別概念である。ラダリングでの階層も初期には形式的な下位型関係だけに限定されない。',
        '本文u0216-004のannotated inference structureは、PDF190の最新revisedとreview_015_016_terms.jsonに合わせて「注釈付きの推論構造」へ統一した。',
    ],
    'source_anomaly_policy': 'PDF207のサムライ型についての肯定文は原書どおり扱い、否定を補わず既存の注記を保持した。PDF194の原文空protected図形3単位は空訳を保持した。凍結原文・元の用語提案・既存glossaryは変更していない。',
    'unresolved': [],
    'completed_at': datetime.now(timezone.utc).isoformat(),
}
output_path = 'standards/proposals/review_017_018_terms.json'
save(output_path, review)
progress = read('workflow/review_017_018-progress.json')
progress['status'] = 'complete'
progress['terms_review_path'] = output_path
progress['terms_review_hash'] = digest(output_path)
progress['terms_review_summary'] = review['summary']
progress['updated_at'] = datetime.now(timezone.utc).isoformat()
save('workflow/review_017_018-progress.json', progress)
print(json.dumps(review['summary'], ensure_ascii=False))
print(output_path, digest(output_path))
