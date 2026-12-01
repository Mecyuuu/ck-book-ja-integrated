"""Focused, evidence-preserving display of the frozen terminology candidate ledger.

The complete before/source strings remain in restore-global-term-working.json.
This view is for lexical consistency, not a replacement for packet source reviews.
"""
from pathlib import Path
import json, re, sys

P = Path(__file__).resolve().parents[1]
D = json.loads((P / 'workflow/restore-global-term-working.json').read_text())
patterns = {
    'type':'種類|種別|タイプ|型|種', 'construct':'構築|構成|構造|構文|作成|形成|作る',
    'view':'観点|見方|見解|表示|視点|捉え|参照|見る|見れば|見られ|見な|みな|概観|検討|図',
    'reasoning':'推論|考え|判断', 'list':'一覧|列挙|列記|挙げ|示|記|list|リスト',
    'manager':'管理|責任者|経営|マネー', 'difference':'違い|異な|相違|違う|違っ|変わ',
    'object':'対象|オブジェクト|目的|object', 'complete':'完全|完成|すべて|全体|全面|十分|全部|全面|完了|終',
    'combination':'組合|組み合|合わせ|複合|組む|組ん|併用|組合せ', 'specify':'仕様|規定|記述|定め|示す|明記|列挙|specify|規準|設定',
    'rule':'規則|原則|経験則|法則|不文律|rule|Rules|規制|ルール', 'control':'管理|統制|control|Control',
    'operation':'処理|稼働|活動|操業|業務|運用|機能', 'method':'方法|メソッド|法|Methods|Method',
    'subject':'主題|話題|テーマ|内容|事項|科目|課題|取組|被験|対象', 'modelling':'モデル化|Modelling|表記法',
    'planning':'計画|planning', 'universal':'universal|UNIVERSAL|普遍|全称|一般', 'task':'作業|課題|Tasks|任務|用事|タスク',
    'residence':'入居|持ち家|residence|居住', 'context':'背景|状況|一環|場面|場合|観点|環境|文脈',
    'norm':'norm|Norm|Norms', 'house':'住宅|住居|家|house', 'feature':'特性|特色|機能|性質|長所|特徴',
    'actor':'主体|factor|actor|Actor|行為者', 'artifact':'人工物|成果物|実装|システム',
    'reflect':'反映|映し|映す|表す|考慮|示|REFLECT|考え|対応', 'commitment':'確約|約束|意思|関与|責任',
    'concept':'コンセプト|考え方|concept|CONCEPT', 'aggregate':'集約|まと|集合|組合',
    'requirement':'要件|要求|requirements|条件', 'class':'種類|class|分類|Class', 'finding':'発見|見いだ|探|見つ|finding|観測|検出',
    'model':'Model|model|知識|方式', 'baseline':'基本|基礎|標準', 'assessment':'審査|assessment|判定|assess',
    'framework':'枠組|Framework|framework', 'unit':'単位|部門|組織', 'domain':'領域|domain|Domain|知識|分野',
    'instance':'場合|例|インスタンス|instance|Instance', 'inference':'推論|inference|として|機能|生成',
    'diagnosis':'diagnosis|diagnostic|診断', 'utility':'有用|効用|事業|実用|utility',
    'functionality':'機能', 'relation':'関係|relation|関連', 'household':'家庭|household',
    'observable':'観測可能|observable|観察可能|観測|観察', 'component':'部品|要素|component',
    'allocation':'割当|割り当|allocation', 'practitioner':'実務|専門家|従事|実践',
    'knowledge specification':'仕様|仕様化', 'task template':'テンプレート|task', 'assignment':'代入|割当|割り当',
    'knowledge sharing':'知識の共有|共有', 'invariant':'不変|固定', 'resource':'人員|リソース|resource|Resources|資源',
    'academic':'学術|Academic|学究|理論|アカデミ', 'composition':'構成|分解|合成|組立|組み立',
    'agent':'主体|agent|因子|Agent|エージェント', 'expertise':'熟練|専門|Expertise',
    'domain knowledge':'領域|domain|知識', 'rule instance':'ルールのインスタンス|rule|ルール',
    'partial':'一部|部分|不完全', 'preference':'希望|嗜好|好み|選好', 'complaint':'苦情|不満|主訴|不具合',
    'knowledge acquisition':'知識を獲得|Knowledge Acquisition', 'validation':'検証|妥当性|validation',
    'initiative':'主導|取組|取り組|発議', 'project management':'プロジェクトの管理|管理',
    'housing application':'住宅|housing', 'rent':'rent|賃貸|賃料', 'assembly':'組立|組み立',
    'ordinal':'順序|ORDINAL|ordinal', 'hook':'hook|Hook|フック', 'efficiency':'効率',
    'knowledge engineer':'知識技術者|knowledge engineer|技術者', 'knowledge base':'知識ベース|knowledge base',
    'task decomposition':'タスクの分解|分解', 'scheduling':'schedule|Schedule|スケジュール|計画',
    'manifestation':'manifestation|徴候|現れ', 'generate-and-test':'generate|生成|検査',
    'controller':'Controller|controller|制御器', 'feasibility study':'実現可能性の調査|実現可能性',
    'deliverable':'提供物|成果物|納入', 'differential':'鑑別|differential', 'system structure':'システムの構造|構造',
    'candidate unit':'候補|作業単位', 'repository':'蓄積|保管|格納|リポジトリ',
    'completeness':'完全|網羅', 'receiving signal':'受信|receive', 'annotation':'注記|注釈',
    'application domain':'アプリケーション|領域', 'attribute':'attribute|属性|Characteristic',
    'subtype':'下位|subtype', 'supertype':'上位|supertype', 'subtype hierarchy':'階層|下位|一般化',
    'aggregation':'集約|aggregation', 'inference structure':'推論|構造', 'knowledge role':'ロール|仮説',
    'domain mapping':'領域|mapping', 'functional role':'役割|ロール', 'transfer function':'伝達|transfer|関数',
    'prediction':'予測|prediction', 'constraint':'制約|constraint|組立', 'criterion':'基準|criterion',
    'hypothesis':'仮説|hypothesis', 'knowledge elicitation':'知識を獲得|知識', 'architecture':'Architecture|architecture|構造',
    'generalization':'一般化|generalization', 'reuse':'再利用|Reuse|reuse', 'worksheet':'表|ワークシート',
    'competence':'Competence|能力', 'applicant':'applicant|申請者', 'resource allocation':'資源|配分|割当',
    'explicit knowledge':'明示|知識', 'knowledge-value chain':'知識の価値|知識価値|連鎖',
    'knowledge transfer':'知識の移転|知識移転|移転', 'creative design':'創造|設計', 'truth value':'真理値|出力',
    'decision category':'決定|カテゴリ|目標', 'parameter':'parameter|パラメータ',
    'guideline':'指針|ガイドライン', 'unstructured interview':'非構造|面接', 'probe':'質問|問いかけ',
    'rule induction':'ルールの帰納|帰納', 'office assignment':'執務室|割当', 'head of group':'グループ|責任者',
    'message':'メッセージ|message', 'secondary process':'支援|補助|プロセス',
    'object-oriented primitive':'オブジェクト指向の基本機能', 'model state':'モデルの状態',
}

def windows(s, spans, radius):
    ranges=[]
    for a,b in spans:
        a=max(0,a-radius); b=min(len(s),b+radius)
        if ranges and a<=ranges[-1][1]: ranges[-1]=(ranges[-1][0],max(b,ranges[-1][1]))
        else:ranges.append((a,b))
    return ' … '.join(('…' if a else '')+s[a:b].replace('\n',' / ')+('…' if b<len(s) else '') for a,b in ranges)

rows=[]
for c in D:
    e=c['en'];j=c['current_ja'];term=c['term_en']
    em=list(re.finditer(re.escape(term).replace(r'\ ',r'[ -]'),e,re.I))
    ep=windows(e,[(m.start(),m.end()) for m in em],45) if em else e[:180]
    pat=patterns.get(term)
    jm=list(re.finditer(pat,j,re.I)) if pat else []
    if len(j)<=210: jp=j
    elif jm: jp=windows(j,[(m.start(),m.end()) for m in jm],35)
    else:jp=j
    rows.append({'index':c['candidate_index'],'id':c['id'],'term':term,'en_context':ep,'ja_context':jp})
(P/'workflow/restore-global-term-contexts.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')

full_terms={'task type','knowledge type','annotated inference structure','information type','car-observable','household type','application assessment','residence assignment','norm value','control regimen','internal memory','method configuration','knowledge specification','knowledge sharing','rapid prototyping','object type','object class','entry action','exit action','efficiency','functionality'}
remaining=[(c,r) for c,r in zip(D,rows) if not (len(c['en'])<130 and len(c['current_ja'])<180) and c['term_en'] not in full_terms]
start=int(sys.argv[1]);end=int(sys.argv[2]);print('Focused remaining',len(remaining),'range',start,end)
for c,r in remaining[start:end]:
    ep=r['en_context'];jp=r['ja_context']
    if len(ep)>260:ep=ep[:130]+' … '+ep[-120:]
    if len(jp)>260:jp=jp[:130]+' … '+jp[-120:]
    print(r['index'],r['term'],r['id'],'E:',ep,'J:',jp)
