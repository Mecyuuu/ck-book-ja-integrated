import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROPOSAL = ROOT / 'standards/proposals/draft_019_020_terms.json'

DETAILS = {
    'construct': ('knowledge_elicitation_dimension', ['u0217-006', 'u0218-004', 'u0218-005', 'u0225-030', 'u0226-052'], '要素を区別するdimensionをconstructと呼ぶ明示的定義と、尺度に沿う評定の説明に一致する。領域スキーマのconceptや表9.1のcontrol constructとは別義として扱う。'),
    'cluster analysis': ('statistical_technique', ['u0218-005', 'u0219-022'], '要素と構成概念を関連付ける類似性評定行列を分析する統計技法という説明に一致する。知識の型を定義する領域スキーマそのものではない。'),
    'dendrogram': ('similarity_diagram', ['u0226-053', 'u0227-121'], '本文と図8.6の原画像を照合。要素・構成概念の類似性階層を示し、グリッドに近い位置で結合するほど類似性が高いという方向を確認した。'),
    'rule induction': ('knowledge_elicitation_technique', ['u0218-008', 'u0228-022', 'u0229-057'], '領域データからルールを導き、ルール例の生成とルール型で表せるパターン探索に用いるという本文に一致する。ルールインスタンスとルール型を混同していない。'),
    'office assignment': ('case_task', ['u0218-010', 'u0219-026', 'u0219-027', 'u0231-018'], '研究グループの人々を執務室に配置する事例であり、一般の割当てタスクの具体例とする定義に一致する。'),
    'head of group': ('case_person_role', ['u0219-028', 'u0220-008', 'u0224-036'], 'Thomasが研究グループの責任者であることと、project責任者・managerとは別の職務として記述する本文とラダーに一致する。'),
    'manager': ('case_person_role', ['u0219-028', 'u0220-018', 'u0224-037'], 'Evaがadministrative managementを担当することが明示される。head of groupと同じ管理者にまとめない採用語を確認した。'),
    'hacker': ('case_attribute', ['u0220-040', 'u0224-068', 'u0226-051'], '本文がプロトコル8aのimplementing systemsに関する個人的特徴から導いた軸と説明するため、攻撃者等の意味を持ち込まず、実装する／しないの属性として扱う。'),
    'information object': ('communication_content_object', ['u0232-012', 'u0233-024', 'u0234-013', 'u0236-003'], 'タスクの入出力や実行結果となり、異なるエージェントのタスク間で交換する対象という記述に一致する。通信行為そのものと区別する。'),
    'information exchange specification': ('communication_model_component', ['u0232-008', 'u0233-011', 'u0233-017', 'u0234-007'], '通信モデルの第3の層であり、個別トランザクション内部のメッセージ構造の詳細を定める。図9.1のpart-ofの向きとも一致し、型の上下位関係として扱わない。'),
    'communication type': ('communication_classification', ['u0232-008', 'u0233-017', 'u0234-003'], '事前定義されたタイプとパターンによるメッセージプロトコルの組立てという説明に一致する。この範囲では後続節の具体的な種類を創作して定義に加えない。'),
    'message protocol': ('communication_protocol', ['u0232-008', 'u0234-003'], '通信タイプとパターンに基づくメッセージ交換の構造を指す。第8章の自己報告記録を意味するprotocolと区別している。'),
    'leaf task': ('task_decomposition_element', ['u0234-006', 'u0234-013', 'u0236-003', 'u0236-004'], 'not decomposed furtherという明示的定義を保持。通信分析では伝達関数も含めた末端タスクと、その入出力情報を調べる。'),
    'top task': ('task_decomposition_root', ['u0234-010', 'u0234-012'], '共有・分散という実行主体の条件だけでなく、分析対象の最上位のタスクであることを定義内にも明記した。'),
    'communication operator': ('pseudocode_operator', ['u0236-009', 'u0237-010', 'u0237-013', 'u0237-048'], '表9.1のSENDとRECEIVE等の基本通信操作に一致する。構文自体を原表記で保護し、訳はnotesに添えている。'),
    'control construct': ('pseudocode_control_element', ['u0236-009', 'u0237-025', 'u0237-028', 'u0237-041', 'u0237-044'], '順次実行・反復・条件分岐・排他選択／非排他選択などの制御要素を指す。第8章の心理学的なconstructとは別義である。'),
    'multiagent system': ('system_approach', ['u0238-013', 'u0239-009', 'u0240-015'], '複数の主体が通信・交渉・協力し、分散した負荷管理を遂行するというHomebotsの説明に一致する。'),
    'intelligent agent': ('agent_kind', ['u0238-013', 'u0238-014', 'u0239-004'], '電力網のノードが通信・計算能力を備え、顧客や電力事業者の代理となる本事例の文脈に一致する。人間だけをエージェントとする定義ではない。'),
    'demand-side management': ('energy_service', ['u0238-012'], '原文が明示するat the customer’s premisesに定義を絞り、この段落で説明されない供給側管理との比較を定義へ追加しない。'),
    'load balancing': ('energy_management_activity', ['u0239-010'], 'ソフトウェアエージェントによるdynamic and automatic load balancingの明示的記述に一致する。'),
    'demand saving': ('energy_management_outcome', ['u0239-006', 'u0239-007'], '配電網での需要の削減が、投資の削減・先送りと柔軟な料金・契約による顧客費用削減につながるという説明に一致する。')
}

REVISIONS = {
    'top task': '通信分析の出発点として、複数のエージェントが共有または分担して遂行する最上位のタスク。通信計画はその遂行に対応する対話全体を扱う。',
    'demand-side management': '顧客の施設内で行う需要の管理。第9章では、情報通信技術を用いて提供する新しい顧客サービスの一つとして挙げられる。'
}

terms = copy.deepcopy(json.loads(PROPOSAL.read_text()))
assert len(terms) == 21 and len(DETAILS) == 21
for term in terms:
    category, ids, reason = DETAILS[term['en']]
    term.update(conceptual_category=category, source_unit_ids=ids, review_reason=reason, translation_decision='retain_draft_ja', decision='accept')
    if term['en'] in REVISIONS:
        term['original_definition_ja'] = term['definition_ja']
        term['definition_ja'] = REVISIONS[term['en']]
        term['decision'] = 'accept_with_definition_revision'

source_hashes = {packet: hashlib.sha256((ROOT / f'corpus/packets/pages-{packet[2:]}-compact.json').read_bytes()).hexdigest() for packet in ['pp217-228', 'pp229-240']}
receipt = {
    'agent': '/root/review_019_020',
    'status': 'independently_reviewed',
    'basis': '凍結されたPDF217–240のcompact原文とdraft全804単位を全件実読照合。表8.2・8.3、図8.1–8.10、図9.1–9.5、表9.1を原PDFのレンダリングでも確認。21語の採用語・定義・概念関係を個別に検査した。',
    'proposal_hash': hashlib.sha256(PROPOSAL.read_bytes()).hexdigest(),
    'source_hashes': source_hashes,
    'terms': terms,
    'unresolved': []
}
(ROOT / 'standards/proposals/review_019_020_terms.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print('Reviewed terms:', len(terms), '; definition revisions:', len(REVISIONS))
