import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


proposal = 'standards/proposals/draft_021_022_terms.json'
terms = copy.deepcopy(read(proposal))
reasons = {
    'core information object': 'PDF244–247では転送がトランザクションの目的となる情報オブジェクトを指し、CM-2のRole欄で中核か補助かを区別する。領域型の下位型でなく、情報項目の役割としての定義と関係を採用。',
    'supporting information item': 'PDF246の追跡記録・説明・ヘルプ・通知等の例とPDF256の導入判断の所属基準を確認。中核情報オブジェクトの送信を補助する情報項目であり、導入判断を設計モデルへ移していない定義を採用。',
    'message': 'PDF246の単一トランザクション内の入札・応答・再入札、PDF248の1文からの複数メッセージ分解、PDF256の1つ以上のメッセージという記述を確認。transactionとの関係は構成要素であり、下位型ではない。',
    'information exchange specification': 'PDF246–247で第3層、内部のメッセージのタイプと構造、構文形式と媒体という2つの精緻化軸を確認。CM-2は仕様を記述する様式であり、トランザクションそのものや通信計画との型継承を意味しない。前範囲の同名概念への定義補強として採用。',
    'communication type': 'PDF248–249の意図＝目的×コミットメントと表9.4の3区分各4タイプを確認。受信側への意図する効果を表す分類であり、命題内容やタスク型との区別を保持している。前範囲の同名概念への補強として採用。',
    'task delegation': '表9.4の委任側の区分にRequest、Require、Order、Reject-tdが入ることを原画像と照合。task adoptionとは目的の区分が異なり、分析型／合成型などのタスク型分類には属さない。',
    'task adoption': '表9.4の引受け側の区分にPropose、Offer、Agree、Reject-taが入ることを原画像と照合。知識モデルのタスク型やタスク分解ではなく、メッセージの目的の分類として採用。',
    'pure information exchange': '表9.4の第3区分のAsk、Reply、Report、Informを確認。タスクの委任・引受けに対置される目的の分類であり、communication model全体の情報交換と範囲を混同しない定義を採用。',
    'commitment': 'PDF248–249で目的をどの程度の強さで追求するかという第2軸を確認。Request/Proposeの未確約、Require/Offerの条件付き確約、Order/Agreeの確約済み、Rejectの拒否という差異に基づく。',
    'illocutionary force': 'PDF247のCM-2とPDF248の明示的対比で、他方のエージェントに対して意図する効果を確認。実際に達成された効果や命題の内容に置き換えず、発話行為の側面として採用。',
    'locutionary nature': 'PDF248のactual contentとwhat is actually being saidに対応する。発話行為・メッセージの内容の側面であり、意図する効果であるillocutionary forceと対置する定義を採用。',
    'conversation policy': 'PDF250本文で通信パターンがsometimes known as conversation policiesと呼ばれることを確認。図9.9は排他的分岐を含むメッセージパターン集であり、一般的な会話マナーや組織方針の意味にはしない。',
    'walk-through': 'PDF253–254で同僚によるレビュー、通信計画の頭の中でのシミュレーション、構造・網羅性・ヘルプ等の検査を確認。通信モデルの妥当性確認技法として採用。',
    'Wizard of Oz': 'PDF254では人間の専門家が予定システムを演じる基本形に加え、Homebotsの例では非専門家でも試せると明記。専門家が必須条件に見えないよう定義を補正し、別室・端末だけの通信・開発前の利用という特徴を保持。',
    'heuristic evaluation': 'PDF254の10指針とPDF255のNielsenの手法名を確認。ユーザビリティの評価手法であり、CommonKADSのassessmentタスク型およびevaluate基本推論とは別概念として採用。',
    'balancing (models)': 'PDF255–256の他モデルとの境界・つながり、エージェント能力の追加、組織的整合、構造保存型設計、形式・媒体・補助情報の所属基準を確認。市場均衡や負荷平衡とは異なるモデル間整合性の活動として採用。',
    'application assessment': 'PDF259の入力が申請者と住宅のデータ、出力が基準適合の可否という説明、およびPDF262・264の第3タスクを確認。assessmentの住宅事例での具体化であり、適合した候補から受け手を決めるresidence assignmentと区別。',
    'residence assignment': 'PDF261本文、PDF262組織図、PDF263活動図、PDF264表のTASK列とWHERE列を照合。同一語句がタスクと組織部門を指すため、「住宅の割当て」と「住宅割当て部門」を文脈で区別する定義と代替訳を採用。',
    'assigner': 'PDF262の部門内の職種とPDF264の申請評価・住宅割当ての実行者を確認。人の組織的役割であり、推論入出力の知識ロールとは異なるためperson_roleとして採用。',
    'priority calculator': 'PDF259とPDF261の既存プログラムについて、住宅ごとに申請者の優先順位一覧を計算すると確認。OM-2の資源欄に含まれるソフトウェア資源であり、知識資産としての割当てルール自体とは区別。',
    'urgency handling': 'PDF259の特別な規則・規制が適用される緊急案件と、PDF260の自動化＋担当者の専門研修という解決策を確認。人員の余力と技能の確保を区別する定義を採用。',
    'assignment rules': 'PDF261の特定住宅の申請者を選ぶ知識、PDF264の割当てタスクの知識資産とプログラムが保有する説明を確認。評価基準や緊急案件ルールとの区別を保ち、知識資産の一種として採用。',
    'urgency rules': 'PDF261の緊急案件に適用する特別な規則・規制とPDF264の異なる時期・情報源、解釈の余地を確認。通常の割当てルールと別の知識資産として挙げられていることに基づく定義を採用。',
    'primary process': 'PDF261の製品を提供するプロセスという定義、PDF262の業務プロセスを少なくとも2サブプロセスに分ける指針、PDF263の活動図を確認。主プロセスと副次プロセスは業務分解の関係であり、型継承にはしない。',
    'secondary process': 'PDF261–263で主プロセスを支える活動を記述し、研修・評価などが例示されることを確認。主プロセスの下位型ではなく、支援関係と業務分解の構成部分として採用。',
    'REQUEST (communication type)': '表9.4のTask delegation分類とPDF249のRequest/Propose定義を確認。協力条件を交渉したいが未確約の段階を表す。通信タイプ内の目的による分類であり、形式的なクラス継承は主張しない。',
    'REQUIRE (communication type)': '表9.4のTask delegation分類とPDF249のRequire/Offer定義を確認。送信側の事前の確約と受信側の確約を求める条件付き確約が、REQUESTとの相違である。',
    'ORDER (communication type)': '表9.4のTask delegation分類とPDF249のOrder/Agree定義を確認。原文どおりエージェントが確約し、それに従ってタスクを遂行することを示す。一般語の命令から意味を増補しない。',
    'REJECT-td (communication type)': '表9.4とPDF249のReject-td/ta定義で、tdはtask delegationを表すことを確認。委任における確約・協力の拒否であり、REJECT-taとは目的の区分が異なる。',
    'PROPOSE (communication type)': '表9.4のTask adoption分類、PDF249の未確約の協力交渉、PDF252のBID-MESSAGEのタイプを確認。基本推論proposeは新しい設計要素を生成する機能であり、本語とは別概念として明示。',
    'OFFER (communication type)': '表9.4のTask adoption分類とPDF249の条件付き確約を確認。PDF251ではユーザーに自由な選択肢として提示するヘルプ・説明も通常OFFERとなると述べるため、その用法を併記する定義を採用。',
    'AGREE (communication type)': '表9.4のTask adoption分類とPDF249のOrder/Agree定義を確認。確約を行ってそれに従って行動する段階を表す引受け側の通信タイプとして採用。',
    'REJECT-ta (communication type)': '表9.4のTask adoption分類とPDF249のReject-td/ta定義を確認。PDF252で参加辞退のOPT-OUT-MESSAGEがこのタイプに対応することも確認。',
    'ASK (communication type)': '表9.4の純粋な情報交換の区分とPDF249のAsk/Reply定義、図9.9のASK→REPLYを確認。他エージェントへの情報の問い合わせという意図を表す。',
    'REPLY (communication type)': '表9.4の純粋な情報交換の区分とPDF249のAsk/Reply定義を確認。先行する問い合わせへの応答という条件により、INFORMと区別される。',
    'REPORT (communication type)': '表9.4の分類とPDF249のReport定義、図9.9のORDER/AGREE→REPORTを確認。以前合意したタスク目標への行動後に達成状況を知らせるため、単なる情報提示とは区別。',
    'INFORM (communication type)': '表9.4の分類とPDF249のInform定義を確認。事前の依頼・合意を伴わない独立した情報提供という条件を保持。PDF252のAUCTION-DATA-MESSAGEにも対応する。',
}
assert len(terms) == len(reasons) == 37
definition_changes = []
for term in terms:
    term['decision'] = 'accept'
    term['translation_decision'] = 'retain_draft_ja'
    term['definition_decision'] = 'retain_draft_definition'
    term['relations_decision'] = 'retain_draft_relations'
    term['review_reason'] = reasons[term['en']]
    if term['en'] == 'Wizard of Oz':
        before = term['definition_ja']
        term['definition_ja'] = '人間が予定される知識システムの役を演じ、別室のエンドユーザーとコンピュータ端末だけを通じて通信して、システムとの通信の妥当性を調べる実験的な技法。典型的には専門家が演じるが、Homebotsの事例では非専門家でも試せるとされる。システム開発前にも利用できる。'
        term['definition_decision'] = 'revise_definition_to_include_explicit_nonexpert_variant'
        definition_changes.append({'en': term['en'], 'field': 'definition_ja', 'before': before, 'after': term['definition_ja'], 'issue': reasons[term['en']]})

source_units = {
    u['id']: u
    for name in ('pp241-252', 'pp253-264')
    for u in read('corpus/packets/pages-' + name[2:] + '-compact.json')['units']
}
for term in terms:
    assert all(unit_id in source_units for unit_id in term['source_unit_ids'])
    assert set(term['source_pdf_pages']).issubset({source_units[unit_id]['page'] for unit_id in term['source_unit_ids']})

output = {
    'agent': '/root/review_021_022',
    'status': 'independently_reviewed',
    'basis': '凍結されたPDF241–264のcompact原文とdraft全456単位を実読・個別照合。図9.6–9.10、表9.2–9.8、表10.1–10.4、図10.1–10.2を原画像でも確認。draft提案37語について採用訳・定義・上下位／部分全体／支援関係・固有概念を独立に確認した。',
    'proposal_hash': sha(proposal),
    'source_hashes': {name: sha('corpus/packets/pages-' + name[2:] + '-compact.json') for name in ('pp241-252', 'pp253-264')},
    'terms': terms,
    'review_changes': definition_changes,
    'decision_summary': {'accepted': 37, 'rejected': 0, 'japanese_term_changes': 0, 'definition_changes': 1, 'relation_changes': 0},
    'unresolved': [],
}
path = ROOT / 'standards/proposals/review_021_022_terms.json'
path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
print(path.relative_to(ROOT), output['decision_summary'])
