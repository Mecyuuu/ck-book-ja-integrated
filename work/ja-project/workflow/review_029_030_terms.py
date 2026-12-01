"""Independent review decisions for the nine PDF337–360 term proposals."""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


proposal_path = "standards/proposals/draft_029_030_terms.json"
proposals = json.loads((ROOT / proposal_path).read_text())
terms = copy.deepcopy(proposals)
reasons = {
    "schema modularization": "PDF344–345の二つのUSES構文を確認。大きな領域スキーマの分割と、全定義または選択定義の取り込みを扱い、型の一般化・下位型関係とは異なる。採用語とacts_on関係を認める。",
    "universal quantification": "PDF343のFORALLと本文の二つの暗黙の仮定を確認。前件の住宅申請一般と、後件の概念（クラス）の値に関する記述を区別している。本文の形式上の問題を、翻訳側で解決済みのものに変えない定義を認める。",
    "logical variable": "x:residence-application、VAR x, y:employeeと二従業員の例を確認。変数が参照するインスタンスと型の定義を区別し、異なる対象への参照が必要になるという説明に一致。",
    "representation core": "図13.9の灰色でない領域と本文のintersectionを照合。特定タスク型に対する複数の手法固有スキーマに共通する最低限の知識型を指し、灰色の修正策・行動は手法固有の拡張である。",
    "empirical-validation pattern": "PDF359は同じパターンが多くのタスク固有手法に現れることを述べている。仮説の提示・データ収集による検査・実観測との比較・採用／棄却はすべて確認できる。一方、当該パターン自身をループで反復するという規定はないため、定義の『反復可能な』を、複数の手法に共通するという説明へ修正する。",
    "organization-specific task template": "PDF359の記録の蓄積、用語の領域への適合、社内利用者・新規参加者への分かりやすさ、知識管理者の責任を確認。specialization_ofは一般のタスクテンプレートを組織に合わせた利用上の特殊化を示し、領域スキーマの形式的なSUB-TYPE-OF関係を主張するものではない。",
    "task-selection task": "PDF360では中間タスクの手法に選択機能を置き、その出力で複数の手法のうち一つを選ぶ。選択対象が手法でも原文名称はtask-selection taskであり、method-selection taskへ改名しない定義を認める。",
    "method configuration": "PDF359末から360冒頭を接続して確認。タスクテンプレートはタスク型に合わせた手法のパッケージであり、PSMからタスク知識を構築するときには知識技術者がその構成を担う。タスク手法がPSMのタスクへの具体化であるという直前の説明とも整合する。",
    "NMF": "PDF341でneutral model formatの原名、数学モデルを表現する言語という位置付け、等式・式・数学モデルへの利用を確認。区別する対象は単なる実行環境一般ではなくsimulation environmentであるため、定義を『シミュレーション環境』に精密化する。既存glossaryのNMF項目を拡充し、重複した新規項目にはしない。",
}
new_definitions = {
    "empirical-validation pattern": "世界の状態について仮説を立て、データ収集によって検査し、仮説と実際の観測結果を比較して採用または棄却する推論パターン。多くのタスク固有の手法に共通して現れ、PSMはタスク固有の専門用語に依存せずこのパターンを捉えられる。",
    "NMF": "数学モデルを表現するneutral model format（中立モデル形式）。モデルと、そのモデルを実行するシミュレーション環境を区別し、非専門家にもモデルを理解・表現しやすくすることを主要な目的とする。CommonKADSの知識モデリング言語では等式・式・数学モデルの記述に利用する。",
}
for term in terms:
    term["review_reason"] = reasons[term["en"]]
    term["translation_decision"] = "retain_draft_ja"
    term["definition_decision"] = "retain_draft_definition"
    term["decision"] = "accept"
    term["relations_checked"] = True
    if term["en"] in new_definitions:
        term["definition_before"] = term["definition_ja"]
        term["definition_ja"] = new_definitions[term["en"]]
        term["definition_decision"] = "revise_for_source_precision"
        term["decision"] = "accept_with_definition_revision"

result = {
    "agent": "/root/review_029_030",
    "status": "independently_reviewed",
    "basis": "PDF337–360の原文とdraft全414単位を一つずつ実読対照。図13.2–13.9、形式仕様・コード、推論カタログ全10ページを原画像でも確認。9語の採用語・定義・関係を個別に審査。",
    "proposal_path": proposal_path,
    "proposal_hash": sha(proposal_path),
    "source_hashes": {"pp" + n: sha(f"corpus/packets/pages-{n}-compact.json") for n in ("337-348", "349-360")},
    "terms": terms,
    "summary": {"reviewed_terms": len(terms), "ja_retained": len(terms), "definitions_retained": 7, "definitions_refined": 2, "unresolved_count": 0},
    "unresolved": []
}
(ROOT / "standards/proposals/review_029_030_terms.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"summary": result["summary"], "terms": [{k: t[k] for k in ("en", "ja", "definition_ja", "decision", "review_reason")} for t in terms]}, ensure_ascii=False, indent=2))
