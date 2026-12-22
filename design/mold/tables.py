"""P0 calculation workbook: part basis, BOM, ejectors, validation and T0 data."""
import xlsxwriter
from xlsxwriter.utility import xl_col_to_name
from urllib.parse import quote
from project import *

book=xlsxwriter.Workbook(str(OUT/f'ARC14_{REV}.xlsx'))
book.set_properties({'author':'JIANGJINGZHE 江景哲','title':'ARC-14 / A1515 模具開發檢討','comments':REV+'｜供設計審查，非加工發行版'})
def fmt(**options):
    return book.add_format(dict({'font_name':'Microsoft JhengHei','font_size':10,'font_color':'#163744',
                                 'valign':'vcenter','text_wrap':True},**options))

title=fmt(bold=True,font_color='white',font_size=15,bg_color='#143948',indent=1)
note=fmt(bg_color='#E3F2F1',font_color='#246460',indent=1)
header=fmt(bold=True,bg_color='#137878',font_color='white',align='center')
params=fmt(bg_color='#FFF2D7',font_color='#0D608D',bold=True,align='center')
calc=fmt(bg_color='#D7ECEA',font_color='#0E6060',bold=True,num_format='#,##0.000',align='center')
warn=fmt(bg_color='#FCE2D4',font_color='#96421F',bold=True)
link=fmt(font_color='#007778',underline=1)
shade=fmt(font_color='#155368',bg_color='#EBF5FC',bold=True,align='center')
sty={}
for r in range(2):
    for kind,number in [('txt','General'),('n','0.000'),('i','0'),('p','0.0%'),('pct','0.00%'),('v','0.0000')]:
        sty[r,kind]=fmt(bg_color=['#F0F5F7','#FFFFFF'][r],align='left' if kind=='txt' else 'right',
                        num_format=number,indent=1)


def sheet(name,label,why,cols,widths,head=3):
    ws=book.add_worksheet(name)
    ws.hide_gridlines(2);ws.set_landscape();ws.set_paper(8);ws.fit_to_pages(1,0)
    ws.set_margins(.32,.32,.5,.5);ws.set_tab_color('#14787B')
    ws.set_footer('&LARC-14  /  TW '+REV+'     檢討用&R&P / &N')
    ws.merge_range(0,0,0,len(cols)-1,'ARC-14    /    '+label+'     •     '+REV,title)
    ws.merge_range(1,0,1,len(cols)-1,why,note)
    ws.set_row(0,36);ws.set_row(1,34);ws.set_row(head,32)
    ws.write_row(head,0,cols,header)
    for j,w in enumerate(widths):ws.set_column(j,j,w)
    ws.freeze_panes(head+1,2);ws.repeat_rows(0,head);ws.set_zoom(85)
    return ws


def row(ws,idx,values,kinds=None,height=26):
    ws.set_row(idx,height)
    for j,v in enumerate(values):
        k=(kinds or {}).get(j,'txt' if isinstance(v,str) else 'n')
        ws.write(idx,j,v,sty[idx%2,k])


def complete(ws,cols,end,head=3):
    ws.autofilter(head,0,end,cols-1)


w=sheet('01 模次試算','一套共模座，六組可換模仁｜射出量與鎖模力',
        '藍字黃底可填。淨件以常溫體積估重；料樹含豎澆道、冷料穴與澆口，先換算收縮後體積。修改試算不會更新 CAD。鎖模力是面積法下限，非推薦機台噸數。',
        ['組別','生產內容','穴','色','材質','假設縮率','密度 g/cm³','淨件 mm³','冷道模內 mm³','淨重 g','冷料 g','每模 g','冷料比','投影 mm²','力下限 tf','中心 X','中心 Y','批用量 kg','備註'],
        [11,24,7,9,10,12,12,13,15,11,11,12,11,12,13,11,11,13,37],5)
for col,name,v in [(0,'目標套數',10000),(3,'平均模壓 MPa',60),(6,'計算係數',1.25)]:
    w.merge_range(2,col,2,col+1,name,header);w.write_number(2,col+2,v,params)
    w.data_validation(2,col+2,2,col+2,{'validate':'decimal','criteria':'>','value':0})
w.set_row(2,29)
w.merge_range('A4:S4',('H1：頭部 1 件外購，不計入射出料重。' if DIRECT else '')+'單一模座分批生產，每組各打一模才配一套。每模量不含換料、清料及不良。按 1/(1-s) 各穴放大。投影為 0.01 mm 網格近似，含流道。',note)
w.set_row(3,24)
for j,g in enumerate(GROUPS,6):
    k=j+1;net=g['resin_mass'];cold=g['cold_mass'];total_mass=net+cold
    row(w,j,[g['key'],g['name'],len(g['stations']),g['color'],g['material'],g['shrink'],g['density'],g['net'],g['feed'],
             0,0,0,0,g['area'],0,g['cx'],g['cy'],0,['C02 單穴偏載及原版頭試配' if DIRECT else '背窗與薄鋼確認','試退球芯；留意三支路失衡','兩支路；檢查腕孔與孔軸','單穴偏置；檢查偏載','低計量；改多套共出評估','冷料占比高，微銷需先短射'][j-6]],{2:'i',5:'pct'},32)
    for pos,formula,value in [(9,f'H{k}*G{k}/1000',net),(10,f'I{k}*(1-F{k})^3*G{k}/1000',cold),
            (11,f'J{k}+K{k}',total_mass),(12,f'K{k}/L{k}',cold/total_mass),
            (14,f'N{k}*$F$3*$I$3/9806.65',g['area']*75/9806.65),(17,f'L{k}*$C$3/1000',total_mass*10)]:
        w.write_formula(j,pos,'='+formula,sty[j%2,'p' if pos==12 else 'n'],value)
net,cold=total()
w.set_row(12,30);w.write(12,0,'每套',header)
for j,exp,val in [(2,'SUM(C7:C12)',PIECES),(7,'SUM(H7:H12)',sum(g['net'] for g in GROUPS)),(9,'SUM(J7:J12)',net),
                  (10,'SUM(K7:K12)',cold),(11,'SUM(L7:L12)',net+cold),(12,'K13/L13',cold/(net+cold)),
                  (14,'MAX(O7:O12)',max(g['area'] for g in GROUPS)*75/9806.65),(17,'SUM(R7:R12)',10*(net+cold))]:
    w.write_formula(12,j,'='+exp,calc if j!=12 else sty[0,'p'],val)
w.write(12,18,'鎖模力欄取最大單模值',note)
w.conditional_format('M7:M12',{'type':'cell','criteria':'>=','value':.8,'format':warn})
w.merge_range('A15:S15','下限 tf = 投影面積 mm² × 平均模內壓力 MPa × 係數 / 9806.65。模壓 60 MPa、係數 1.25 及 10,000 套只是可改算例。冷料負擔應用實際首件及料頭秤重覆核。',note);w.set_row(14,32)

w=sheet('02 料件DFM',f'{len(PART)} 種射出件｜原版與開模版差異',
        '軸向指原零件局部座標。小拔模比例為整個製品表面三角面片面積篩查，含孔、入子與配合面，不能直接當缺陷率。孔位與接觸面需另外配研。',
        ['件號','品名','模組','件數','主抽軸','樹脂','原體積 mm³','改版 mm³','體積變化','外廓 X','外廓 Y','外廓 Z','小於 0.25°','小於 1°','關鍵特徵 mm','工程檢討'],
        [10,12,10,8,9,10,14,14,13,11,11,11,13,13,43,55])
if DIRECT:
    row(w,4,['01','標準人仔頭','外購',1,'—','—']+['—']*8+['自備原版頭實物為準','不製模，不列入射出料重。依第 12 表記錄樣頭試配。'],{3:'i'},46)
for n,r in PART.items():
    axis,ctq,memo=REVIEW[n];a,b=r['draft']
    row(w,n+3,[f'{n:02d}',r['title'],r['tool'],r['qty'],axis,r['resin'],r['src'],r['vol'],r['vol']/r['src']-1,
               *r['bounds'],a/100,b/100,ctq,memo],{3:'i',8:'p',12:'pct',13:'pct'},46)
complete(w,16,15)

w=sheet('03 穴位澆口',f'{PIECES} 穴｜模座中心座標 mm',
        '俯視公模，+X 向右、+Y 向上；孔口及腹板為分模面 Z=0。定位 X/Y 是該穴的產品基準與進膠截面交點，非質心。橫流道直徑為斷面直徑。',
        ['穴號','零件','X','Y','模內容積 mm³','投影 mm²','幹徑','支徑','進膠 X','進膠 Y','口寬','口厚','平段長','排氣 X','排氣 Y','氣槽寬','初深','手置入子'],
        [14,17,10,10,15,12,10,10,12,12,10,10,10,12,12,10,10,13])
idx=4
for g in GROUPS:
    for a in g['stations']:
        row(w,idx,[a['id'],PART[a['n']]['title'],a['x'],a['y'],a['v'],a['projected'],
                   g['main'] if len(g['stations'])>2 else '無直幹',g['branch'],*a['gate'],*a['vent'],'有' if a['loose'] else '—'])
        idx+=1
complete(w,18,idx-1)

w=sheet('04 模具BOM','一套共用件與六組換模件｜逐件編號',
        '共用件僅計一次。X、Y、Z 為 CAD 成品包絡，含凸芯及頭部，均非毛坯尺寸。質量按鋼 7.85 g/cm³ 估算；螺紋、油槽及倒角等簡化，須按供應商採購圖確認。',
        ['組別','圖號','中文名稱','規格／mm','材質建議','來源','件數','最大 X','最大 Y','最大 Z','淨體積 mm³','估重 kg'],
        [11,15,26,34,16,15,9,13,13,13,18,13])
for j,(key,o) in enumerate(all_rows(),4):
    dims=SIZES[o['code']][:3]
    row(w,j,[key,o['code'],o['title'],o['spec'],o['mat'],o['make'],1,*dims,o['volume'],o['volume']*7.85e-6],{6:'i',11:'v'})
complete(w,12,j)
w.write(j+1,0,'合計',header);w.write_formula(j+1,6,f'=SUM(G5:G{j+1})',calc,len(all_rows()));w.write_formula(j+1,11,f'=SUM(L5:L{j+1})',calc,sum(r['volume']*7.85e-6 for k,r in all_rows()))

w=sheet('05 頂針','六組上頂板｜逐梢配磨記錄',
        '模組上頂出板各自更換。總長包含頭部；端部隨形，長度指到最高端，精確形狀取 STEP；上頂板座標與 PL 同原點。',
        ['組別','頂銷編號','承力點','X','Y','桿徑','頭徑','頭高','含頭長','頭底 Z','端頂 Z','實磨長度','備註'],[12,15,13,13,13,11,11,10,13,12,12,16,30])
idx=4
for g in GROUPS:
    for i,(x,y,d,t) in enumerate(g['pins']):
        code=ejector_id(g['key'],i);bb=SIZES[code]
        row(w,idx,[g['key'],code,t,x,y,d,bb[0],4 if t=='抓料' else 3 if d>=1.5 else 2.5,*bb[2:],'',
                   'Z 形抓料，模外卸料' if t=='抓料' else '按對應模穴配磨及防轉'])
        w.write_blank(idx,11,None,params);idx+=1
complete(w,13,idx-1)

w=sheet('06 模座孔系','A1515 40-40-60｜共用板座標及水路',
        '板孔參考資料，未發加工。Z 起迄由小至大，座標為基準中心；水路沿 X 向貫通。R1–R26 列各換模包的共用避空孔，依實際上頂板不同裝入對應頂銷。',
        ['特徵','位置','X','Y','名義徑','Z 下','Z 上','孔型／說明'],[19,24,14,14,14,14,14,53])
features=[]
def feat(label,loc,xy,d,lo,hi,memo):
    for i,(x,y) in enumerate(xy,1):features.append([label+str(i),loc,x,y,d,lo,hi,memo])
grid=lambda w,h:[(x,y) for x in (-w,w) for y in (-h,h)]
feat('GP','導銷與導套',[(-57,-57),(-57,57),(57,57),(57,-55)],16,-40,40,'右下 Y=-55 防呆；導套 ID16.04 / OD24，採購圖優先')
feat('RP','回位梢',grid(28,57),12,-115,0,'公模板孔 Ø12.06；承板 Ø12.24')
feat('TC','上下固定板',grid(60,28),10,-150,60,'上 M10×30、下 M10×120，非貫通鎖付')
feat('ES','上下頂板',grid(36,68),6,-130,-100,'M6×20，頭在下頂板')
feat('H','公母模仁',grid(35,35),6,-40,40,'各側 4-M6×25，自背鎖入各側入子；非貫通')
feat('DP','模仁偏位定位',[(-35,4),(35,-5)],5,-29,29,'各側 Ø5×19，盲孔')
feat('R','承板／公模板',[(x,y) for x,y,d in DATA['relief']],0,-70,-17,'共用頂銷避空，所列為避空徑')
for j,(_,_,d) in enumerate(DATA['relief']):features[j-len(DATA['relief'])][4]=d
for z in [27,-27]:
    feat('W'+('A' if z>0 else 'B'),'母模' if z>0 else '公模',[(0,-14.5),(0,14.5)],6,z,z,'軸沿 X -75 至 +75；兩端底孔 Ø8.8 深10，牙規待定')
feat('KO','下固定板',[(0,0)],35,-150,-130,'機台頂棍通道')
feat('LR','定位環',[(-37.5,0),(37.5,0)],6,42,70,'PCD 75，2-M6×20')
for i,v in enumerate(features,4):row(w,i,v,height=31)
complete(w,8,i)

w=sheet('07 開合檢核','剛體幾何｜合模、分步開模及頂出',
        '先過濾不相交外框，再以 OCCT 共體積檢查；門檻 0.00001 mm³。共用模座自行核一次，各組追加組內與模座交叉配對。不是連續掃掠、模流或變形分析。',
        ['模組','狀態','開距','頂出量','精查對數','超限對數','結果'],[14,22,15,15,16,16,43])
idx=4
for key,_,_,_ in counts():
    for state,r in get(key+'_check').items():
        op=state.startswith('open');ej=state.startswith('lift')
        row(w,idx,[key,'合模' if state=='closed' else '開模' if op else '頂出',84 if ej else float(state[4:]) if op else 0,
                   float(state[4:]) if ej else 0,r['pairs'],len(r['hits']),str(r['hits']) if r['hits'] else '未見超限交疊'],{4:'i',5:'i'});idx+=1
complete(w,7,idx-1)

w=sheet('08 模外退芯','手置入子｜單件切澆口後沿軸退出',
        '數值為假設剛性時之重疊體積 mm³。軸向為模具座標；橙色為必須撓曲的球窩，剛體不能直接退芯。模型已脫離模座，測試不與開模結果混用。',
        ['入子','方向']+[k+' mm' for k in next(iter(SLIPS.values()))['mm3']]+['峰值 mm³','評估'],[16,14]+[10.5]*13+[15,38])
for i,(code,info) in enumerate(SLIPS.items(),4):
    x,y,z=info['direction'];direction='+X' if x>0 else '-X' if x<0 else '-Y'
    row(w,i,[code,direction,*info['mm3'].values(),info['peak'],'彈性退芯待試；需單穴試片' if info['peak'] else '抽樣未見剛性干涉'])
complete(w,17,i);w.conditional_format(4,2,i,15,{'type':'cell','criteria':'>','value':.00001,'format':warn})

w=sheet('09 介面待定','P1 設計輸入｜藍字欄位由製造端填回',
        '首要取得：射出機接面與最小射出量、材料牌號與實測收縮率、目標套數與關節保持力。輸入值需回填源模型重算，工作簿僅供評審。',
        ['類別','確認項目','本版基準','影響或核對方式','確認值／負責者','日期／結果'],[13,32,40,61,28,20])
for i,a in enumerate(INPUTS,4):
    row(w,i,a,height=52);w.write_blank(i,4,None,params);w.write_blank(i,5,None,params)
complete(w,6,i)

w=sheet('10 T0首件','按穴追溯｜試模量測留白表',
        '填寫試模條件與上下限後，以 5 點先做首件篩查，不作量產能力判定。配合件另記扭力、插拔力、白化、開裂及耐久。量測值為常溫 mm；未填公差時不作合格判定。',
        ['穴號','品名','特徵','標稱','下限','上限','樣 1','樣 2','樣 3','樣 4','樣 5','均值','極差','篩查','料號／批次','機台與條件','外觀／配合'],
        [14,13,19,12,11,11,11,11,11,11,11,11,11,18,21,27,28])
idx=4
for g in GROUPS:
    for c in g['stations']:
        n=c['n'];r=idx+1;row(w,idx,[c['id'],PART[n]['title'],*CTQ[n]],height=32)
        for j in [4,5,6,7,8,9,10,14,15,16]:w.write_blank(idx,j,None,params)
        w.write_formula(idx,11,f'=IF(COUNT(G{r}:K{r})<5,"",AVERAGE(G{r}:K{r}))',sty[idx%2,'v'],'')
        w.write_formula(idx,12,f'=IF(COUNT(G{r}:K{r})<5,"",MAX(G{r}:K{r})-MIN(G{r}:K{r}))',sty[idx%2,'v'],'')
        w.write_formula(idx,13,f'=IF(COUNT(E{r}:K{r})<7,"待填",IF(AND(MIN(G{r}:K{r})>=E{r},MAX(G{r}:K{r})<=F{r}),"區間內","超限"))',shade,'待填')
        idx+=1
complete(w,17,idx-1)
w.conditional_format(f'N5:N{idx}',{'type':'text','criteria':'containing','value':'超限','format':warn})

w=sheet('11 參考依據','台灣業界資料與 CNS 查核表',
        'CNS 僅由國家標準網路服務系統核對題名、類號與現行狀態，尚未以標準全文逐條驗證。尺寸圖和材料表採供應商公開資料。點選文件編號連到來源。',
        ['文件','名稱','查核層級','本案採用範圍'],[22,55,28,78])
for i,(key,name,status,note1,url) in enumerate(SOURCES,4):
    row(w,i,[key,name,status,note1],height=57)
    w.write_url(i,0,quote(url,safe=':/?=&-.'),link,key)
complete(w,4,i)
if DIRECT:
    w=sheet('12 原版頭試配','外購 01 + 胸腔 02｜原版頭實樣驗證',
        '先由左端缺口側的小檔開始。每檔使用與胸腔相同製程。選能保持、能平順轉動且不傷底孔的最小檔。若非 06 檔，M01 須依實測修訂。',
        ['點數','自由跨寬 mm','後綴','來料樣頭／批號','跨寬實測','底孔實測','插入深度','落座','轉矩 N·mm','拔出力 N','反覆後鬆緊','白化／痕跡','判定'],
        [10,15,12,26,14,14,14,13,17,16,20,20,15])
    for j,span in enumerate(STEPS,4):
        row(w,j,[j-3,span,f'{round(span*100)}'],{0:'i'},35)
        for col in range(3,13):w.write_blank(j,col,None,params)
    w.merge_range('A12:M12','胸腔一體柱：高 5.70，短軸 4.64，槽寬 1.00；5.00 是長軸自由跨寬，並非頭孔直徑。頭殼、頭髮及配件不包含在模具內。',note)
    w.set_row(11,32)
    w.write_url('A14',SOURCE,link,'公開尺寸參考 A')
    w.write_url('D14',ALT_SOURCE,link,'公開尺寸參考 B')
    w.merge_range('A16:M16','兩份公開參考的孔徑不同，非官方公差。請用實際樣頭試配後定版。',note)
book.close()
