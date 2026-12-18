@echo off
setlocal
rem JobRadarTW portable installer
set "JR_UPDATE=%~f0"
powershell.exe -NoProfile -NoLogo -STA -Command "$s=[IO.File]::ReadAllText($env:JR_UPDATE,[Text.Encoding]::UTF8); & ([scriptblock]::Create($s.Substring($s.LastIndexOf('# BEGIN-JOBRADAR')+16)))"
if errorlevel 1 (
 echo JobRadar update stopped. See details above.
 pause
 exit /b 1
)
exit /b 0
# BEGIN-JOBRADAR
$ErrorActionPreference='Stop'
$inputFile=$env:JR_UPDATE
$folder=[IO.Path]::GetDirectoryName($inputFile)
$dest=if([IO.Path]::GetFileName($folder) -eq 'JobRadar'){$folder}else{Join-Path $folder 'JobRadar'}
if (Get-Process -Name 'JobRadar','JobRadar-*' -ErrorAction SilentlyContinue) { throw 'Close JobRadar before updating.' }
[void][IO.Directory]::CreateDirectory($dest)
function Test-JRRegular([string]$path) {
    if ([IO.File]::GetAttributes($path) -band [IO.FileAttributes]::ReparsePoint) { throw "Linked path skipped: $path" }
}
Test-JRRegular $dest
$update=Join-Path $dest 'Update.cmd'
if (Test-Path -LiteralPath $update) {
    Test-JRRegular $update
    if (![IO.File]::ReadAllText($update).Contains('rem JobRadarTW portable installer')) { throw 'Update.cmd belongs to another program.' }
}
$target=Join-Path $dest 'JobRadar-V2.2.exe'
$old=@()
foreach ($entry in [IO.Directory]::GetFiles($dest,'JobRadar-V*.exe')) {
    if ([IO.Path]::GetFileName($entry) -notmatch '^JobRadar-V\d+\.\d+(\.\d+)?\.exe$') {continue}
    Test-JRRegular $entry
    $meta=[Diagnostics.FileVersionInfo]::GetVersionInfo($entry)
    if ($meta.ProductName -ne 'JobRadarTW Portable') {
        if ($entry -eq $target) { throw 'Destination occupied by another program.' }
        continue
    }
    if ([version]$meta.FileVersion -gt [version]'2.2.0.0') {throw 'Newer version already installed.'}
    if ($entry -ne $target) { $old+=$entry }
}
$workDir=Join-Path $dest ('.jr-'+[guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($workDir)
try {
    $source = Join-Path $workDir 'Radar.cs'
    $iconFile = Join-Path $workDir 'Radar.ico'
    $program = Join-Path $workDir 'JobRadar.exe'
    Write-Host '1/3   Preparing Windows desktop application...'
    $code = @'
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Net;
using System.Collections;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;
using System.Xml.Linq;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Markup;
using System.Windows.Threading;
using System.Windows.Input;
using System.Globalization;

[assembly:System.Reflection.AssemblyProduct("JobRadarTW Portable")]
[assembly:System.Reflection.AssemblyFileVersion("2.2.0.0")]
public class Job {
 public string Name="",Company="",Place="",Body="",Pay="",Edu="",Kind="",Industry="",Until="",Source="",Link="",Seen="";
 public int Min,Max;
}
public class Profile {
 public int Salary=30000, Hour=0;
 public string Interests="研究 企劃 行銷 情報 調查 AI 自動化 產品 遊戲 電商 策略 分析 風控 SEO";
 public List<string> Stars=new List<string>(), Block=new List<string>();
 public Dictionary<string,string> Hidden=new Dictionary<string,string>(),Stages=new Dictionary<string,string>(),First=new Dictionary<string,string>();
 public Dictionary<string,Job> Archive=new Dictionary<string,Job>();
 public List<Job> Manual=new List<Job>();
}
public class Row {
 public Job J;public string Key,Topic,Why,Ask,Future,Risk,Basis;
 public bool Pt,Far,Check,Remote,UnknownEdu;public string Reason="";
 public int Score{get;set;}
 public string Name{get{return J.Name;}}
 public string Readable{get{return (Unit==""?"待遇待確認":Unit)+(J.Min>0?"  $"+J.Min.ToString("N0")+(J.Max>J.Min&&J.Max<9999999?" – "+J.Max.ToString("N0"):" 起"):"");}}
 public string Unit;
 public string Caption{get{return (Reason!=""?"未推薦 · ":UnknownEdu?"學歷待確認 · ":"")+(Remote?"全遠端":J.Place)+"   |   "+Readable;}}
 public string Company{get{return J.Company;}}
 public string Mark{get;set;}
 public Dictionary<string,string> Urls=new Dictionary<string,string>();
}
public class Radar {
 static string root=AppDomain.CurrentDomain.BaseDirectory;
 static string profile=Path.Combine(root,"profile.json");
 static Profile p=new Profile();
 static List<Job> raw=new List<Job>();
 static List<Row> rows=new List<Row>();
 static JavaScriptSerializer JS(){return new JavaScriptSerializer{MaxJsonLength=80000000,RecursionLimit=120};}
 static string TextOf(object value){return Regex.Replace(WebUtility.HtmlDecode(Regex.Replace(Convert.ToString(value)??"","<[^>]*>"," "))??"",@"\s+"," ").Trim();}
 static string Cut(string s,int n){return s.Length<=n?s:s.Substring(0,n);}
 static string Norm(string s){return Regex.Replace((s??"").Normalize(NormalizationForm.FormKC).Replace("臺","台").ToLowerInvariant(),@"[\s【】()·\-－]","");}
 static bool Has(string s,string pattern){return Regex.IsMatch(s??"",pattern,RegexOptions.IgnoreCase);}
 static int Number(string s){int n;return int.TryParse(Regex.Match((s??"").Replace(",","").Replace("，",""),@"\d+").Value,out n)?n:0;}
 static string Day(){return DateTime.Today.ToString("yyyy-MM-dd");}
 static bool Expired(string s){
 var m=Regex.Match(s??"",@"^(\d{3,4})[-/.]?(\d\d)[-/.]?(\d\d)");
 if(!m.Success)return false;int y=Number(m.Groups[1].Value);if(y<1)return false;
 return ((y<1000?y+1911:y)*10000+Number(m.Groups[2].Value)*100+Number(m.Groups[3].Value))<int.Parse(DateTime.Today.ToString("yyyyMMdd"));
 }
 static bool Safe(string s){
 Uri u;return Uri.TryCreate(s,UriKind.Absolute,out u)&&(u.Scheme=="https"||u.Scheme=="http")&&u.Host!=""&&!u.IsLoopback&&u.UserInfo=="";
 }
 static string[][] topics={
 new[]{"市場研究|競品|商業分析|情報|調研|資料分析|數據分析|研究助理","市場研究","資料蒐集、競品比較與分析報告，可往市場研究或商業分析發展。","能自己提出研究問題和解讀數據嗎？資料輸入佔幾成？"},
 new[]{"遊戲企劃|遊戲設計|系統企劃|產品設計|產品企劃|產品經理","產品企劃","需求分析、原型設計及測試，有機會累積獨立作品。","能參與功能設計與測試，還是主要負責例行維護？"},
 new[]{"自動化|AI應用|AI工具|程式開發|Python|API串接|低程式碼|生成式AI","數位工具","拆解流程、串接工具和驗證成果，可累積自動化接案能力。","能否自行設計流程？重複輸入及人工校對各佔多少時間？"},
 new[]{"電商|營運企劃|行銷|SEO|社群經營|廣告投放|數位廣告|品牌企劃","數位經營","經營通路、分析轉換率與測試廣告，未來可用在自己的產品。","能看到投放數據並決定下一步嗎？上架、客服、出貨佔幾成？"},
 new[]{"調查|徵信|反詐|洗錢防制|風控|風險管理|稽核|理賠","調查判讀","可運用調查經驗，練習交叉比對、證據判讀與風險分析。","能獨立分析案件嗎？有沒有即時警報和每日件數要求？"},
 new[]{"內容企劃|腳本|影片剪輯|平面設計|文案|撰稿|網站設計|編輯|旅遊企劃","內容創作","選題、編輯與成效分析，可往內容經營或創作接案發展。","能自行選題和保存作品集嗎？每天要產出幾篇？"},
 new[]{"專案|策劃|企劃|策略|課程設計","專案規劃","提案、驗證與進度規劃，適合練習拆解問題。","前三個月可以獨立完成哪項成果？會議和行政工作佔幾成？"}
 };
 static string KeyOf(Job j,bool pt){
 string a=Norm(j.Place),t=Norm(j.Name);
 string shift=Regex.Match(t,"大夜|早班|晚班|夜班|日班|午班|輪班").Value;
 return Regex.Replace(Norm(j.Company),"股份有限公司|有限公司","")+"|"+Regex.Replace(a,"^(台北市|新北市)","")+"|"+shift+"|"+Regex.Replace(t,"無經驗可|經驗不拘|急徵|誠徵|人員|急聘|歡迎新鮮人|月薪[0-9,]+元?","")+"|"+pt;
 }
 static Row Analyze(Job j,bool saved){
 string a=Regex.Replace(Norm(j.Place),@"^(台灣)?\d*",""),t=Norm(j.Name+j.Body+j.Place),title=Norm(j.Name),pay=j.Pay??"";
 if(title==""||String.IsNullOrWhiteSpace(j.Company))return null;
 bool remote=Has(t,"全遠端|完全遠端|100%遠端|全程遠端|全台居家上班")&&!Has(t,"非全遠端|非完全遠端|部分遠端|混合辦公");
 bool local=Has(a,"^(台北市)?(萬華|大安|大同|中正)區|^(新北市)?(永和|中和|三重|板橋)區");
 bool far=!remote&&!local&&Has(a,"基隆市|桃園市|新竹[縣市]|苗栗縣|台中市|彰化縣|南投縣|雲林縣|嘉義[縣市]|台南市|高雄市|屏東縣|宜蘭縣|花蓮縣|台東縣|澎湖縣|金門縣|連江縣");
 bool pt=Has(j.Kind+j.Name,"兼職|工讀|計時|部分工時|短期打工|臨時工|part.time")||(!Has(j.Kind+j.Name,"全職|正職|full.time")&&Has(pay,"時薪|日薪"));
 string unit=Has(pay,"月薪|月給|按月|每月|^月$")?"月薪":Has(pay,"時薪|按時|每小時|^時$")?"時薪":Has(pay,"日薪|按日|^日$")?"日薪":"";
 bool edu=Has(j.Edu,"不拘|不限|無限制|免學歷");
 if(j.Min>=9999999)j.Min=0;
 string reason="";
 if(Expired(j.Until))reason="已過截止日";
 else if((!local&&!remote&&!far)||(pt&&far))reason="地區不符或地點不明";
 else if(Has(Norm(j.Company+j.Industry+j.Name),"傳產|傳統製造|鋼鐵|紡織|塑膠製品|金屬加工|機械製造|營造|水電|土木|五金製造|加工廠|工業社|製造業|機電工程|工業股份")||Has(t,"作業員|生產線|產線|流水線|品檢員|包裝員|機台操作|無塵室|工廠|科技廠|技術學徒|機電維修|設備維修|電梯安裝|非破壞檢測|揀貨|理貨|倉儲物流|電話行銷|搬運工|傳產"))reason="產業或工作類型";
 else if(!edu&&Has(j.Edu,"高中|高職|大學|國中|專科|碩士|博士|學士"))reason="明列學歷要求";
 else if(j.Min>0&&(!pt&&unit=="月薪"&&j.Min<p.Salary||pt&&unit=="時薪"&&j.Min<p.Hour))reason="薪資低於門檻";
 bool check=j.Min<=0||unit==""||(!pt&&unit!="月薪")||Has(pay+t,"面議|含加班|含獎金|含津貼|含全勤|底薪加");
 var topic=topics.FirstOrDefault(x=>Has(title,x[0]))??topics.FirstOrDefault(x=>Has(t,x[0]));
 bool flex=Has(t,"自由排班|彈性排班|自選班|可排班|固定班|班別可選|自選時段"),calm=Has(t,"定時巡|低人流|單純值班|場地管理|場地巡|租借|巡店|自助服務|定點值班"),stress=Has(t,"客服|收銀|尖峰|餐飲|門市|銷售|保全|餐廳|補貨|外場|搬重");
 bool train=Has(t,"帶教|導師|培訓|教育訓練|實作|作品集|進修|從零|指導|培養"),own=Has(t,"獨立規劃|自主|自行安排|獨立作業|彈性上下班|成果導向|自行提案|獨立負責"),varied=Has(t,"專案|企劃|研究|分析|調查|測試|優化|策略|創意|實驗|設計"),sell=Has(t,"作品集|接案|廣告投放|網站設計|電商|自動化|內容創作|剪輯|市場研究|程式開發|數據分析");
 string hit=Regex.Split(p.Interests,@"[\s,，]+").FirstOrDefault(x=>x.Length>0&&t.Contains(Norm(x)));
 var risk=new List<string>();var why=new List<string>();int penalty=0;
 if(Has(t,"高度重複|重複性高|反覆操作|大量輸入|資料標註|大量貼文|計件|產能目標|每小時達|每日件數|高度專注|不得分心|全程監看|即時監控|零失誤|分秒必爭|限時完成|高峰快節奏|即時回覆|業績目標|陌生開發|銷售達標|業績壓力大"))penalty+=60;
 if(Has(t,"抗壓性佳|動作迅速|手腳快")){penalty+=25;risk.Add("速度或抗壓要求");}
 if(Has(t,"經常加班|常態加班|須配合加班")){penalty+=25;risk.Add("加班");}
 if(Has(t,"大量接聽|大量應酬|接待大量")){penalty+=20;risk.Add("密集互動");}
 if(Has(t,"嚴格照表|完全依指令")){penalty+=30;risk.Add("自主性低");}
 if(stress)risk.Add("留意尖峰與體力負擔");
 if(Has(t,"自備.{0,4}車"))risk.Add("需確認自備車輛");
 if(Has(t,"大夜|夜班|輪班"))risk.Add("請確認班別");
 if(check)risk.Add("薪資待確認");if(!edu)risk.Add(j.Edu==""?"學歷未註明，需確認":"學歷條件請核對");
 if(far)risk.Add(Has(t,"供宿|提供住宿|住宿補助")?"有住宿線索，先確認費用及資格":"搬家前確認租金、試用期和培訓條件");
 string category=pt?(calm?"場地管理":"兼職"):(topic==null?"其他正職":topic[1]);
 int[] values=pt?new[]{calm&&!stress?30:stress?4:14,flex?25:10,stress?3:calm?17:10,unit=="時薪"?Math.Min(15,(int)Math.Round(j.Min/18.0)):0,remote?10:a.Contains("萬華區")?8:4}:new[]{(topic!=null?22:0)+(train?13:0),own?20:7,sell?20:topic!=null?10:0,(hit!=null?8:0)+(varied?7:0),stress?2:Has(t,"不加班|週休二日|彈性上下班")?10:5};
 string[] labels=pt?new[]{"低耗能","排班","低壓","時薪","地區"}:new[]{"成長","自主","獨立變現","趣味","環境"};
 int bias=0;foreach(var pair in p.Archive){
 Job old=pair.Value;
 if(pt?!Has(old.Kind+old.Name+old.Pay,"工讀|兼職|計時|時薪"):topic==null||!Has(old.Name,topic[0]))continue;
 if(p.Hidden.ContainsKey(pair.Key)){if(!Has(p.Hidden[pair.Key],"太遠|薪水|排班"))bias-=3;}else if(p.Stars.Contains(pair.Key))bias+=3;
 }
 bias=Math.Max(-8,Math.Min(8,bias));int score=Math.Max(0,Math.Min(100,values.Sum()+bias-penalty));
 if(reason==""){
 if(penalty>=40)reason="速度、重複或壓力過高";
 else if(!pt&&topic==null&&!train)reason="缺乏成長線索";
 else if(far&&(topic==null||hit==null||!train||score<70))reason="搬家條件未達";
 }
 if(!saved&&reason!="")return null;
 if(pt){if(calm)why.Add("有定點管理或巡查線索");if(flex)why.Add("排班有彈性或可固定");if(unit!="時薪")why.Add("實際時薪需換算");}
 else{if(hit!=null)why.Add("符合你關注的「"+hit+"」");if(train)why.Add("有培訓或實作線索");if(own)why.Add("有自主安排線索");if(varied)why.Add("可能參與分析、規劃或測試");}
 if(why.Count==0)why.Add("工作資訊有限，需核對條件與日常節奏");
 string key=KeyOf(j,pt);
 var r=new Row{J=j,Reason=reason,UnknownEdu=!edu,Key=key,Pt=pt,Far=far,Remote=remote,Score=score,Check=check,Topic=category,Why=String.Join("，",why)+"。",Unit=unit,Mark=p.Stars.Contains(key)?"★":"",Risk=String.Join(" · ",risk),Basis=String.Join("　",labels.Select((x,i)=>x+" "+values[i]))+"　偏好 "+bias+"　扣分 "+penalty,Future=pt?"確認單次班長、下班待命及臨時代班頻率，保留完整的創業時間。":topic==null?"確認是否能累積可帶走的作品或技能。":topic[2],Ask=pt?"每小時大約要處理幾件事？能固定排班嗎？尖峰時段有多少人支援？":topic==null?"前三個月能獨立完成哪些工作？":topic[3]};
 if(Safe(j.Link))r.Urls[j.Link]=j.Source;return r;
 }

 static object V(object o,string keys){
 var d=o as Dictionary<string,object>;if(d==null)return null;
 foreach(string k in keys.Split('|')){object v;if(d.TryGetValue(k,out v)&&v!=null&&v.ToString()!="")return v;}return null;
 }
 static IEnumerable<object> Items(object x){var a=x as object[];if(a!=null)return a;return x==null?new object[0]:new[]{x};}
 static string S(object o,string keys){
 object v=V(o,keys);if(v is object[])return String.Join(" ",Items(v).Select(x=>x is Dictionary<string,object>?S(x,"description|name|credentialCategory"):TextOf(x)));
 if(v is Dictionary<string,object>)return TextOf(V(v,"description|name|credentialCategory|value"));
 return TextOf(v);
 }
 static string Get(string url){
 var q=(HttpWebRequest)WebRequest.Create(url);q.UserAgent="JobRadar/2.2 (Windows; personal job search)";q.Accept=url.Contains("/api/")?"application/json":"text/html,application/xml,text/csv,*/*";q.Headers[HttpRequestHeader.AcceptLanguage]="zh-TW,zh;q=0.9,en;q=0.5";q.Timeout=q.ReadWriteTimeout=12000;
 q.AutomaticDecompression=DecompressionMethods.GZip|DecompressionMethods.Deflate;
 if(url.Contains("104.com.tw"))q.Referer="https://www.104.com.tw/jobs/search/";
 using(var response=q.GetResponse())using(var mem=new MemoryStream()){
 response.GetResponseStream().CopyTo(mem);
 byte[] bytes=mem.ToArray();
 try{return new UTF8Encoding(false,true).GetString(bytes).TrimStart('\uFEFF');}
 catch(DecoderFallbackException){return Encoding.GetEncoding(950).GetString(bytes);}
 }
 }
 static void LD(object o,string link,List<Job> dest){
 if(o is object[]){foreach(var z in Items(o))LD(z,link,dest);return;}
 if(V(o,"@graph")!=null)LD(V(o,"@graph"),link,dest);
 if(!S(o,"@type").Contains("JobPosting"))return;
 var addr=V(Items(V(o,"jobLocation")).FirstOrDefault(),"address");var b=V(o,"baseSalary");var v=V(b,"value");string unit=S(v,"unitText").ToUpperInvariant();
 string desc=TextOf(V(o,"description"));
 dest.Add(new Job{Name=S(o,"title"),Company=S(V(o,"hiringOrganization"),"name"),Place=S(addr,"addressRegion")+S(addr,"addressLocality")+S(addr,"streetAddress"),Body=desc,Link=link,Kind=S(o,"employmentType"),Edu=Has(desc,"學歷.{0,4}(不限|不拘)")?"不限":S(o,"educationRequirements"),Pay=Has(S(b,"currency"),"^(TWD|NTD|)$")?(unit=="MONTH"?"月薪":unit=="DAY"?"日薪":unit=="HOUR"?"時薪":""):"",Min=Number(S(v,"minValue|value")),Max=Number(S(v,"maxValue")),Until=S(o,"validThrough")});
 }
 
 static string Region(string s){
 var clean=Regex.Replace(s.Replace("臺","台"),@"[\s\-－]","");
 return Regex.Match(clean,@"(?:台北市|新北市|基隆市|桃園市|新竹[縣市]|苗栗縣|台中市|彰化縣|南投縣|雲林縣|嘉義[縣市]|台南市|高雄市|屏東縣|宜蘭縣|花蓮縣|台東縣|澎湖縣|金門縣|連江縣)(?:[\u4e00-\u9fff]{1,4}?[區鄉鎮市])?").Value;
 }
 static void PayFrom(Job j,string text){
 var m=Regex.Match(text,@"(時薪|月薪|日薪|年薪|薪資面議|面議)\s*(?:NT\$|\$)?\s*([0-9,，]+)?\s*(?:元)?\s*(?:(?:到|至|～|~|－|-)\s*([0-9,，]+))?");
 if(!m.Success)return;
 j.Pay=m.Groups[1].Value;j.Min=Number(m.Groups[2].Value);j.Max=Number(m.Groups[3].Value);
 }
 static string Education(string text){
 var m=Regex.Match(text,@"(?:學歷|學歷要求)\s*[:：]?\s*(?:不拘|不限|無限制)|免學歷|不限學歷");
 if(m.Success)return "學歷不拘";
 return Regex.Match(text,@"(?:學歷\s*)?(?:專科|高中職|高中|高職|國中|大學|碩士|博士)(?:以上|畢業|[、，/](?:專科|大學|碩士|博士))*").Value;
 }
 static List<Job> Cards(string source,string html){
 var output=new List<Job>();string host="https://www."+source+".com.tw";
 string pat=source=="518"?@"/job-[a-zA-Z0-9_-]+\.html":source=="1111"?@"/job/\d+":@"/job/[a-zA-Z0-9]+";
 string anchors=@"<a\b[^>]*?\bhref\s*=\s*[""'](?:(?:https?:)?//(?:www\.)?"+source+@"\.com\.tw)?("+pat+@")(?=[/?#""'])[^>]*>([\s\S]*?)</a\s*>";
 string lean=Regex.Replace(html,@"<(script|style)\b[^>]*>[\s\S]*?</\1\s*>"," ",RegexOptions.IgnoreCase);
 var links=Regex.Matches(lean,anchors,RegexOptions.IgnoreCase).Cast<Match>().Where(x=>TextOf(x.Groups[2].Value).Length>1&&!Has(TextOf(x.Groups[2].Value),@"^(收藏|應徵|查看|立即應徵|我要應徵|儲存職缺|工作內容|更多)$")).ToList();
 for(int i=0;i<links.Count;i++){
 var m=links[i];int start=m.Index+m.Length;
 int end=i+1<links.Count?links[i+1].Index:lean.Length;
 string part=lean.Substring(start,Math.Min(end-start,35000));
 string company="";
 foreach(Match c in Regex.Matches(part,@"<a\b[^>]*href\s*=\s*[""'][^""']*(?:company|/corp/|/org/|/company/|/comp/|/corp-|/company-)[^>]*>([\s\S]*?)</a\s*>",RegexOptions.IgnoreCase)){
 company=TextOf(c.Groups[1].Value).Split('｜','|')[0].Trim();if(company.Length>1)break;
 }
 string plain=Cut(TextOf(part),1600);
 plain=Regex.Split(plain,"收藏職缺|熊快投|已被閱覽|人應徵|儲存工作|類似工作|贊助職缺")[0];
 string name=Cut(TextOf(m.Groups[2].Value),130);
 if(company=="")company=Regex.Match(plain,@"^[\u4e00-\u9fffA-Za-z0-9_（）()．\-]{1,45}?(?:有限公司|公司|事務所|工作室|企業社|商行|基金會|協會)").Value;
 string a=Region(plain);
 if(company.Length<2||a==""||name=="")continue;
 var j=new Job{Name=name,Company=company,Place=a,Body=plain,Link=host+m.Groups[1].Value,Edu=Education(plain),Kind=Has(name,"工讀|兼職|計時")?"兼職":""};
 PayFrom(j,plain);output.Add(j);
 }
 return output;
 }
 static List<Job> Csv(string s){
 var result=new List<Job>();
 using(var input=new Microsoft.VisualBasic.FileIO.TextFieldParser(new StringReader(s.TrimStart('\uFEFF',' ','\n','\r')))){
 input.TextFieldType=Microsoft.VisualBasic.FileIO.FieldType.Delimited;
 input.SetDelimiters(",");input.HasFieldsEnclosedInQuotes=true;
 string[] head=input.ReadFields();if(head==null)throw new FormatException("CSV 空白");
 if(head.Length<18)throw new FormatException("CSV 欄位不足");
 bool hasHeader=head.Any(x=>Has(x,"OCCU_DESC|職務名稱|職缺名稱|職務性質"));
 string[] fields=hasHeader?input.ReadFields():head;
 while(fields!=null){
 if(fields.Length>=18){
 Func<string,int,string> read=(k,pos)=>{
 int n=hasHeader?Array.FindIndex(head,x=>Has(x,k)):-1;
 if(n<0)n=pos;return n<fields.Length?TextOf(fields[n]):"";
 };
 result.Add(new Job{Name=read("OCCU_DESC|職務名稱|職缺名稱",0),Kind=read("WK_TYPE|職務性質",1),Until=read("STOP_DATE|截止日期",7),Body=read("JOB_DETAIL|工作內容",8)+" "+read("EXPERIENCE|工作經驗",10)+" "+read("WKTIME|工作時間",11),Place=read("CITYNAME|工作地點",9),Pay=read("SALARYCD|核薪方式",12),Min=Number(read("NT_L|薪資範圍下限",13)),Max=Number(read("NT_U|薪資範圍上限",14)),Edu=read("EDGRDESC|學歷要求",15),Link=read("URL_QUERY|職缺資料URL",16),Company=read("COMPNAME|公司名稱",17)});
 }
 if(input.EndOfData)break;
 try{fields=input.ReadFields();}catch(Microsoft.VisualBasic.FileIO.MalformedLineException){fields=new string[0];}
 }
 }
 return result;
 }
 static List<Job> Stamp(string source,List<Job> a){
 a.RemoveAll(j=>String.IsNullOrWhiteSpace(j.Name)||String.IsNullOrWhiteSpace(j.Company));
 foreach(var j in a){
 j.Source=source;j.Body=Cut(j.Body,3500);j.Seen=Day();
 if(!Has(j.Edu,"不拘|不限|無限制|免學歷|高中|高職|專科|大學|碩士|博士|國中"))j.Edu=Education(j.Body);
 if(!Has(j.Pay,"時薪|月薪|日薪|年薪|面議|^時$|^月$|^日$")&&Has(j.Body,@"(?:薪資|待遇|報酬)\s*[：:]?\s*(月薪|時薪|日薪)\s*[0-9]"))PayFrom(j,Regex.Match(j.Body,@"(?:薪資|待遇|報酬)\s*[：:]?\s*(月薪|時薪|日薪)\s*[0-9,，]+").Value);
 }
 return a;
 }
 static List<Job> Parse(string source,string s){
 var dest=new List<Job>();
 if(source=="就業通"){
 s=s.TrimStart('\uFEFF',' ','\n','\r','\t');
 if(Has(s,@"^<(?:!doctype|html)"))throw new FormatException("收到 HTML，非職缺資料");
 if(!s.StartsWith("<"))return Stamp(source,Csv(s));
 s=Regex.Replace(s,@"[\x00-\x08\x0B\x0C\x0E-\x1F]","");
 foreach(var x in XDocument.Parse(s).Descendants().Where(e=>e.Elements().Any(a=>a.Name.LocalName=="OCCU_DESC"))){
 var fields=x.Elements().ToDictionary(e=>e.Name.LocalName,e=>e.Value);
 Func<string,string> f=k=>fields.ContainsKey(k)?TextOf(fields[k]):"";
 dest.Add(new Job{Name=f("OCCU_DESC"),Company=f("COMPNAME"),Body=f("JOB_DETAIL")+" "+f("EXPERIENCE")+" "+f("WKTIME"),Kind=f("WK_TYPE"),Place=f("CITYNAME"),Pay=f("SALARYCD"),Min=Number(f("NT_L")),Max=Number(f("NT_U")),Edu=f("EDGRDESC"),Until=f("STOP_DATE"),Link=f("URL_QUERY")});
 }}
 else if(source=="104"&&!s.TrimStart().StartsWith("<")){
 var data=V(JS().DeserializeObject(s),"data");
 foreach(var o in Items(V(data,"list")??data)){
 string u=S(V(o,"link"),"job");if(u.StartsWith("//"))u="https:"+u;if(u.StartsWith("/job/"))u="https://www.104.com.tw"+u;
 string pay=S(o,"salaryDesc|salaryTypeDesc|salary");
 int low=Number(S(o,"salaryLow"));if(low==0&&Has(pay,"月薪|時薪|日薪"))low=Number(pay);
 dest.Add(new Job{Name=S(o,"jobName"),Company=S(o,"custName"),Place=S(o,"jobAddrNoDesc"),Body=S(o,"description|jobDesc"),Edu=S(o,"eduDesc|educationDesc|eduText|optionEdu"),Pay=pay,Kind=S(o,"jobTypeDesc"),Industry=S(o,"coIndustryDesc"),Min=low,Max=Number(S(o,"salaryHigh")),Link=u});
 }}
 else{
 dest=Cards(source,s);
 if(dest.Count>=3||source=="104")return Stamp(source,dest);
 string host="https://www."+source+".com.tw",pattern=source=="1111"?@"/job/\d+":@"/job-[a-zA-Z0-9]+\.html";
 var links=Regex.Matches(s,@"href\s*=\s*[""'](?:(?:https?:)?//"+Regex.Escape(host.Substring(8))+")?("+pattern+@")[""'/?#]",RegexOptions.IgnoreCase).Cast<Match>().Select(m=>host+m.Groups[1].Value).Distinct().Take(5);
 foreach(string u in links.Where(x=>!dest.Any(y=>y.Link==x))){
 Thread.Sleep(2000);string html;try{html=Get(u);}catch(WebException){break;}
 foreach(Match m in Regex.Matches(html,@"<script[^>]*application/ld\+json[^>]*>([\s\S]*?)</script>",RegexOptions.IgnoreCase)){
 string json=m.Groups[1].Value;if(!json.Contains("JobPosting"))continue;
 try{LD(JS().DeserializeObject(json),u,dest);}catch(ArgumentException){}
 }
 }}
 return Stamp(source,dest);
 }
 static Dictionary<string,string[]> Queries(){
 var q=new Dictionary<string,string[]>();
 q["就業通"]="108 100 106 103 220 235 234 241 all".Split(' ').Select(z=>"https://free.taiwanjobs.gov.tw/webservice_taipei/webservice.ashx?count=1000"+(z=="all"?"":"&zipno="+z)+"&T=CSV").ToArray();
 var pages=new[]{1,2};
 q["104"]=pages.SelectMany(n=>"市場研究 兼職 遊戲企劃 場地管理 自動化助理 展場 電商營運 櫃檯工讀 數位行銷 計時人員 商業分析 全遠端 產品企劃 AI應用".Split(' ').Select((word,i)=>"https://www.104.com.tw/jobs/search/?jobsource=2018indexpoc&order=16&asc=0&page="+n+"&mode=s&keyword="+Uri.EscapeDataString(word)+(i<10?"&area=6001001000%2C6001002000":""))).ToArray();
 q["1111"]=pages.SelectMany(n=>"兼職 行銷企劃 場地管理 市場研究 企劃助理 計時".Split(' ').Select(x=>"https://www.1111.com.tw/search/job?c0=100100,100200&ks="+Uri.EscapeDataString(x)+"&page="+n)).ToArray();
 q["518"]=pages.SelectMany(n=>new[]{"3001001013,3001001007,3001001003,3001001010","3001002004,3001002002,3001002010,3001002005"}.SelectMany(a=>new[]{"ai=2","ad="+Uri.EscapeDataString("企劃"),"ad="+Uri.EscapeDataString("行銷")}.Select(filter=>"https://www.518.com.tw/job-index"+(n==1?"":"-P-"+n)+".html?aa="+Uri.EscapeDataString(a)+"&"+filter))).ToArray();
 return q;
 }
 static readonly object gate=new object();
 static string database=Path.Combine(root,"jobs.db");
 public class Batch { public long Time; public List<Job> Jobs; }
 public class Store { public string Format="JobRadar22"; public Dictionary<string,Batch> Pages=new Dictionary<string,Batch>(); }
 static Store store=new Store();
 static void Plain(string f){
 if((File.GetAttributes(f)&FileAttributes.ReparsePoint)!=0)throw new IOException("不處理連結 "+f);
 }
 static void WriteFile(string f,object data){
 if(File.Exists(f))Plain(f);
 string tmp=Path.Combine(root,".jr-"+Guid.NewGuid().ToString("N")+".tmp");
 try{
 string json=JS().Serialize(data);
 using(var fs=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None))
 using(var w=new StreamWriter(fs,Encoding.UTF8)){w.Write(json);w.Flush();fs.Flush(true);}
 if(File.ReadAllText(tmp)!=json)throw new IOException("資料寫入驗證失敗");
 if(File.Exists(f))File.Replace(tmp,f,null);else File.Move(tmp,f);
 }finally{if(File.Exists(tmp))File.Delete(tmp);}
 }
 static void Save(){try{WriteFile(profile,p);}catch(Exception e){MessageBox.Show("儲存失敗 "+e.Message);}}
 static Store ReadDB(){
 Plain(database);
 string text=File.ReadAllText(database);
 if(!text.Contains("\"Format\":\"JobRadar22\""))throw new IOException("保留無法辨識的 jobs.db");
 var data=JS().Deserialize<Store>(text);
 if(data==null||data.Format!="JobRadar22"||data.Pages==null||data.Pages.Values.Any(b=>b==null||b.Jobs==null))throw new IOException("職缺資料格式有誤");
 return data;
 }
 static void Flush(){
 lock(gate){
 long limit=DateTime.UtcNow.AddDays(-7).Ticks;
 foreach(string k in store.Pages.Where(pair=>pair.Value.Time<limit).Select(pair=>pair.Key).ToArray())store.Pages.Remove(k);
 WriteFile(database,store);
 }
 }
 static List<Job> Cache(){
 lock(gate)return store.Pages.Values.Where(b=>b.Time>DateTime.UtcNow.AddDays(-7).Ticks).OrderByDescending(b=>b.Time).SelectMany(b=>b.Jobs).ToList();
 }
 static string Hash(string f){
 using(var sha=System.Security.Cryptography.SHA256.Create())
 using(var stream=File.OpenRead(f))return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","");
 }
 static Profile ReadProfile(string f){
 Plain(f);string text=File.ReadAllText(f);
 var d=JS().Deserialize<Dictionary<string,object>>(text);
 if(d==null||!d.ContainsKey("Stars")||!d.ContainsKey("Archive")||!d.ContainsKey("Salary"))throw new IOException("設定檔不屬於 JobRadar，已保留原檔。");
 return JS().Deserialize<Profile>(text);
 }
 static void Migrate(bool testing=false){
 Plain(root);
 if(File.Exists(profile))p=ReadProfile(profile);
 if(File.Exists(database)){store=ReadDB();return;}
 string parent=testing?Path.Combine(root,"sample"):Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"JobRadarTW");
 string old=Path.Combine(parent,"Desktop2");
 if(!Directory.Exists(old)){Flush();return;}
 Plain(parent);Plain(old);
 if(String.Equals(old.TrimEnd('\\'),root.TrimEnd('\\'),StringComparison.OrdinalIgnoreCase))throw new IOException("請將新版放入獨立 JobRadar 資料夾。");
 string original=Path.Combine(old,"profile.json");
 var verified=new Dictionary<string,string>();
 if(File.Exists(original)){
 ReadProfile(original);
 string h=Hash(original);
 if(!File.Exists(profile))File.Copy(original,profile,false);
 if(Hash(profile)!=h)throw new IOException("新舊設定不同，保留兩份資料，已停止搬移。");
 p=ReadProfile(profile);
 verified[original]=h;
 }
 foreach(string f in Directory.GetFiles(old,"feed-*.json")){
 if(!Regex.IsMatch(Path.GetFileName(f),@"^feed-(104|1111|518|就業通)-[0-9]+\.json$"))continue;
 try{
 Plain(f);string h=Hash(f);string body=File.ReadAllText(f);
 var jobs=JS().Deserialize<List<Job>>(body);
 if(jobs==null||jobs.Count==0||jobs.Any(j=>j==null||String.IsNullOrWhiteSpace(j.Name))||JS().Serialize(jobs)!=body)continue;
 store.Pages[Path.GetFileNameWithoutExtension(f).Substring(5)]=new Batch{Time=File.GetLastWriteTimeUtc(f).Ticks,Jobs=jobs};
 verified[f]=h;
 }catch(Exception){continue;}
 }
 WriteFile(database,store);
 if(JS().Serialize(ReadDB())!=JS().Serialize(store))throw new IOException("職缺搬移驗證失敗，保留舊檔。");
 foreach(var pair in verified)try{Plain(pair.Key);if(Hash(pair.Key)==pair.Value)File.Delete(pair.Key);}catch(IOException){}catch(UnauthorizedAccessException){}
 CleanBuilds(old);
 Flush();
 }
 static void CleanBuilds(string old){
 foreach(string folder in Directory.GetDirectories(old,"build-*")){
 try{
 if(!Regex.IsMatch(Path.GetFileName(folder),@"^build-[a-f0-9]{32}$"))continue;
 Plain(folder);
 string cs=Path.Combine(folder,"Radar.cs");
 if(!File.Exists(cs))continue;
 Plain(cs);
 string sig=Hash(cs);
 if(!KnownSources.Contains(sig))continue;
 if(Directory.GetFileSystemEntries(folder).Any(f=>!new[]{"Radar.cs","Radar.ico","JobRadar.exe","check-error.txt","Build-error.txt"}.Contains(Path.GetFileName(f))||(File.GetAttributes(f)&(FileAttributes.Directory|FileAttributes.ReparsePoint))!=0))continue;
 string program=Path.Combine(folder,"JobRadar.exe");
 if(File.Exists(program)){
 Plain(program);string hash=Hash(program);
 string desktop=Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
 if(!String.IsNullOrWhiteSpace(desktop)&&Directory.Exists(desktop)){
 Plain(desktop);
 foreach(string exe in Directory.GetFiles(desktop,"JobRadar*.exe")){
 if(!Regex.IsMatch(Path.GetFileName(exe),@"^JobRadar(?:-2\.[01](?:-\d{8}-\d{6})?)?\.exe$"))continue;
 Plain(exe);if(Hash(exe)==hash)File.Delete(exe);
 }
 }
 }
 foreach(string name in new[]{"JobRadar.exe","Radar.ico","check-error.txt","Build-error.txt","Radar.cs"}){
 string f=Path.Combine(folder,name);
 if(File.Exists(f)){Plain(f);File.Delete(f);}
 }
 if(Directory.GetFileSystemEntries(folder).Length==0)Directory.Delete(folder,false);
 }catch(IOException){}catch(UnauthorizedAccessException){}
 }
 }
 static readonly string[] KnownSources=new[]{"EFCA77F761DF3992A4A3AD29CAE7FEE773FC59F9119F44807564314C5EF0AA9E","2DCC80A1E42AADEDA20027F6D8288F9AB9082603155617C9F94F2E42D7CF44D7","9444C2D580ED26C56185B8D20589F2E1A6F9362201104D373676C81265633F6E","D0819F08E4E1C018FDBA4E2D5E481DD163C1247199FB15C58C2D7681D48E4B29","41AC24E291F4F561D158DAD67F56D35DA30296FAE167C34A7938E7A8B6028611","C743E1D5904698718BECEEE0501538671BDEFF48540F6DB79163CED4CBAB2C07","A6D81F4827D694D08C31BCAB2FC4D47230B03F276FBDB606959A81C177203F0E","8FB40C6E702C0DBC2D809888DDBEF4CA064B38E4AC87A2BEEC1DA3A5D9E50E6A"};
 static bool busy=false;
 static DateTime last=DateTime.MinValue;
 static Dictionary<string,string> states=new Dictionary<string,string>();
 
 static List<Job> Pull(string group,string u){
 if(group=="就業通"){
 try{var a=Parse(group,Get(u));if(a.Count>0)return a;}
 catch(WebException){throw;}catch(Exception){}
 Thread.Sleep(1500);return Parse(group,Get(u.Replace("&T=CSV","")));
 }
 if(group=="104"){
 try{var a=Parse(group,Get(u));if(a.Count>0)return a;}
 catch(WebException ex){var h=ex.Response as HttpWebResponse;if(h==null||(int)h.StatusCode!=404)throw;h.Close();}
 Thread.Sleep(1500);return Parse(group,Get(u.Replace("/search/?","/search/api/jobs?")));
 }
 return Parse(group,Get(u));
 }
 static void Collect(string group,string[] urls){
 int n=0,ok=0,fail=0;string error="";
 for(int i=0;i<urls.Length;i++){
 try{
 var data=Pull(group,urls[i]);if(data.Count>0){lock(gate)store.Pages[group+"-"+i]=new Batch{Time=DateTime.UtcNow.Ticks,Jobs=data};ok++;n+=data.Count;}else error="讀不到格式或無結果";
 fail=0;
 }catch(WebException ex){var response=ex.Response as HttpWebResponse;int code=response==null?0:(int)response.StatusCode;
 error=code==0?ex.Status.ToString():"HTTP "+code;if(response!=null)response.Close();if(code==403||code==429||code==401||++fail>=2)break;}catch(Exception ex){error=ex is FormatException?Cut(ex.Message,28):ex.GetType().Name;}
 Thread.Sleep(1850);
 }
 string state=group+" "+n+" 筆 ("+ok+"/"+urls.Length+" 批) "+(ok==urls.Length?"完成":(ok>0?"部分成功 ":"失敗 ")+error);
 lock(states)states[group]=state;
 if(!Win.Dispatcher.HasShutdownStarted){
 var current=Cache();
 Win.Dispatcher.BeginInvoke(new Action(delegate{
 if(!busy||current.Count<=raw.Count)return;
 raw=current;Reload();Status.Text=state+"　·　其餘來源更新中…";
 }));
 }
 }
 static void Update(){
 if(busy)return;
 if((DateTime.Now-last).TotalSeconds<90){Status.Text="兩次更新需間隔 90 秒，請點「篩選統計」查看取得狀態。";return;}
 last=DateTime.Now;busy=true;Refresh.IsEnabled=false;lock(states)states.Clear();Status.Text="正在更新四個來源，先顯示已儲存職缺…";
 Task.Factory.StartNew(delegate{
 try{
 Parallel.ForEach(Queries(),x=>Collect(x.Key,x.Value));
 Flush();var loaded=Cache();
 Win.Dispatcher.BeginInvoke(new Action(delegate{
 raw=loaded;busy=false;Refresh.IsEnabled=true;Reload();
 Status.Text="更新檢查 "+DateTime.Now.ToString("HH:mm")+"　"+String.Join("   ",states.Values)+"　·　篩選前筆數，失敗時沿用七天內快取";
 }));
 }catch(Exception e){Win.Dispatcher.BeginInvoke(new Action(delegate{busy=false;Refresh.IsEnabled=true;Status.Text="更新失敗 "+e.Message;}));}
 });
 }

 const string Xaml=@"<Window xmlns=""http://schemas.microsoft.com/winfx/2006/xaml/presentation"" xmlns:x=""http://schemas.microsoft.com/winfx/2006/xaml"" Title=""JobRadar   職涯雷達    2.2"" Width=""1210"" Height=""785"" MinWidth=""940"" MinHeight=""605"" Background=""#0C131D"" Foreground=""#F0F5FA"" FontFamily=""Microsoft JhengHei UI"" FontSize=""15"" WindowStartupLocation=""CenterScreen"" UseLayoutRounding=""True"" TextOptions.TextFormattingMode=""Display"">
<Window.Resources>
<Style TargetType=""Button""><Setter Property=""Background"" Value=""#1A2839""/><Setter Property=""Foreground"" Value=""#EDF5FB""/><Setter Property=""BorderBrush"" Value=""#33475A""/><Setter Property=""Padding"" Value=""13,10""/><Setter Property=""Cursor"" Value=""Hand""/><Setter Property=""Template""><Setter.Value><ControlTemplate TargetType=""Button""><Border x:Name=""B"" BorderThickness=""1"" BorderBrush=""{TemplateBinding BorderBrush}"" Background=""{TemplateBinding Background}"" Padding=""{TemplateBinding Padding}"" CornerRadius=""8""><ContentPresenter HorizontalAlignment=""{TemplateBinding HorizontalContentAlignment}"" VerticalAlignment=""Center""/></Border><ControlTemplate.Triggers><Trigger Property=""IsMouseOver"" Value=""True""><Setter TargetName=""B"" Property=""BorderBrush"" Value=""#77F2CC""/></Trigger><Trigger Property=""IsPressed"" Value=""True""><Setter TargetName=""B"" Property=""Opacity"" Value=""0.66""/></Trigger><Trigger Property=""IsEnabled"" Value=""False""><Setter TargetName=""B"" Property=""Opacity"" Value="".42""/></Trigger></ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter></Style>
<Style TargetType=""TextBox""><Setter Property=""Background"" Value=""#162332""/><Setter Property=""BorderBrush"" Value=""#35495B""/><Setter Property=""Foreground"" Value=""#F1F6F9""/><Setter Property=""CaretBrush"" Value=""White""/><Setter Property=""Padding"" Value=""10,8""/></Style>
<Style x:Key=""H"" TargetType=""TextBlock""><Setter Property=""Margin"" Value=""0,19,0,6""/><Setter Property=""FontWeight"" Value=""Bold""/><Setter Property=""FontSize"" Value=""17""/></Style>
<Style x:Key=""P"" TargetType=""TextBlock""><Setter Property=""TextWrapping"" Value=""Wrap""/><Setter Property=""LineHeight"" Value=""24""/><Setter Property=""Foreground"" Value=""#C3D0DF""/></Style>
</Window.Resources>
<DockPanel>
<Border DockPanel.Dock=""Top"" Background=""#101A26"" Padding=""20,13"" BorderBrush=""#283848"" BorderThickness=""0,0,0,1""><DockPanel><TextBlock DockPanel.Dock=""Right"" Foreground=""#91A7BF"" VerticalAlignment=""Center"" FontSize=""13"">雙北八區 ＋ 全遠端　 /　 每 4 小時自動更新</TextBlock><StackPanel Orientation=""Horizontal""><TextBlock Foreground=""#69E8C1"" FontSize=""23"" FontWeight=""Bold"" Text=""◎  JobRadar""/><TextBlock Text=""　職涯雷達   2.2"" Foreground=""#B5C7DA"" VerticalAlignment=""Center""/></StackPanel></DockPanel></Border>
<Border DockPanel.Dock=""Bottom"" BorderBrush=""#304051"" BorderThickness=""0,1,0,0"" Padding=""15,10""><TextBlock Name=""status"" TextWrapping=""Wrap"" Foreground=""#A0BACB"" FontSize=""12"">啟動中</TextBlock></Border>
<Border DockPanel.Dock=""Left"" Width=""175"" Background=""#0E1823"" BorderBrush=""#283848"" BorderThickness=""0,0,1,0"" Padding=""10,16""><DockPanel><Button DockPanel.Dock=""Bottom"" Name=""settings"" Content=""設定與匯入""/><Button DockPanel.Dock=""Bottom"" Name=""report"" Margin=""0,4,0,8"" Content=""篩選統計""/><ScrollViewer VerticalScrollBarVisibility=""Auto""><StackPanel Name=""nav""/></ScrollViewer></DockPanel></Border>
<Grid><Grid.ColumnDefinitions><ColumnDefinition Width=""46*""/><ColumnDefinition Width=""54*""/></Grid.ColumnDefinitions>
<Border Grid.Column=""0"" BorderBrush=""#2B3A48"" BorderThickness=""0,0,1,0""><DockPanel>
<StackPanel DockPanel.Dock=""Top"" Margin=""18,20,18,10"">
<DockPanel><TextBlock Name=""count"" DockPanel.Dock=""Right"" VerticalAlignment=""Center"" Foreground=""#93ACC0""/><TextBlock Name=""heading"" FontSize=""23"" FontWeight=""Bold""/></DockPanel>
<DockPanel Margin=""0,14,0,10""><Button Name=""refresh"" DockPanel.Dock=""Right"" Content=""更新"" Margin=""8,0,0,0""/><Grid><TextBox Name=""search"" VerticalContentAlignment=""Center"" ToolTip=""搜尋職稱、公司、技能或地點""/><TextBlock Text=""搜尋職稱、公司或技能"" Foreground=""#93A8C1"" Margin=""12,0,0,0"" VerticalAlignment=""Center"" IsHitTestVisible=""False""><TextBlock.Style><Style TargetType=""TextBlock""><Setter Property=""Visibility"" Value=""Collapsed""/><Style.Triggers><DataTrigger Binding=""{Binding Text, ElementName=search}"" Value=""""><Setter Property=""Visibility"" Value=""Visible""/></DataTrigger></Style.Triggers></Style></TextBlock.Style></TextBlock></Grid></DockPanel>
<TextBlock Name=""hint"" Foreground=""#A6B9CA"" FontSize=""13"" TextWrapping=""Wrap""/></StackPanel>
<ListBox Name=""jobs"" Background=""Transparent"" Foreground=""#EEF4FC"" BorderThickness=""0"" ScrollViewer.HorizontalScrollBarVisibility=""Disabled"" ScrollViewer.VerticalScrollBarVisibility=""Auto"" HorizontalContentAlignment=""Stretch"" VirtualizingStackPanel.IsVirtualizing=""True"" VirtualizingStackPanel.VirtualizationMode=""Recycling"">
<ListBox.ItemContainerStyle><Style TargetType=""ListBoxItem""><Setter Property=""Template""><Setter.Value><ControlTemplate TargetType=""ListBoxItem""><Border x:Name=""cell"" Background=""Transparent"" Padding=""18,14"" BorderBrush=""#263644"" BorderThickness=""0,0,0,1""><ContentPresenter/></Border><ControlTemplate.Triggers><Trigger Property=""IsMouseOver"" Value=""True""><Setter TargetName=""cell"" Property=""Background"" Value=""#192A38""/></Trigger><Trigger Property=""IsSelected"" Value=""True""><Setter TargetName=""cell"" Property=""Background"" Value=""#163A3A""/><Setter TargetName=""cell"" Property=""BorderBrush"" Value=""#4DD9B3""/></Trigger></ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter></Style></ListBox.ItemContainerStyle>
<ListBox.ItemTemplate><DataTemplate><DockPanel><StackPanel DockPanel.Dock=""Right"" Margin=""12,0,0,0"" VerticalAlignment=""Center""><TextBlock Text=""{Binding Score}"" FontSize=""23"" FontWeight=""Bold"" Foreground=""#78EFCC""/><TextBlock Text=""{Binding Mark}"" Foreground=""#F2CB91"" HorizontalAlignment=""Center""/></StackPanel><StackPanel><TextBlock Text=""{Binding Name}"" TextTrimming=""CharacterEllipsis"" FontWeight=""Bold"" FontSize=""17"" Foreground=""#F4F8FC""/><TextBlock Text=""{Binding Company}"" TextTrimming=""CharacterEllipsis"" Foreground=""#A0B4C6"" Margin=""0,6,0,5"" FontSize=""13""/><TextBlock Text=""{Binding Caption}"" TextTrimming=""CharacterEllipsis"" Foreground=""#C7D6E5"" FontSize=""14""/></StackPanel></DockPanel></DataTemplate></ListBox.ItemTemplate>
</ListBox></DockPanel></Border>
<Grid Grid.Column=""1"" Background=""#111C29"">
<TextBlock Name=""empty"" TextWrapping=""Wrap"" VerticalAlignment=""Center"" Margin=""34"" LineHeight=""28"" Foreground=""#A8BCCE""/>
<DockPanel Name=""detail"" Margin=""23,18,20,16"" Visibility=""Collapsed"">
<WrapPanel DockPanel.Dock=""Bottom"" Margin=""0,14,0,0""><Button Name=""open"" Margin=""0,0,6,5"" Background=""#74EBC7"" Foreground=""#092C27"" FontWeight=""Bold"" Content=""查看原職缺 ↗""/><Button Name=""star"" Margin=""0,0,6,5"" Content=""收藏""/><Button Name=""hide"" Margin=""0,0,6,5"" Content=""不感興趣""/><Button Name=""stage"" Margin=""0,0,0,5"" Content=""應徵進度""/></WrapPanel>
<ScrollViewer Name=""scroll"" VerticalScrollBarVisibility=""Auto""><StackPanel Margin=""0,0,12,0"">
<TextBlock Name=""topic"" Foreground=""#8DAEC1"" FontSize=""13""/>
<TextBlock Name=""name"" FontSize=""24"" FontWeight=""Bold"" TextWrapping=""Wrap"" Margin=""0,10,0,7""/>
<TextBlock Name=""company"" Style=""{StaticResource P}""/>
<TextBlock Name=""pay"" TextWrapping=""Wrap"" Foreground=""#72EEC7"" FontWeight=""Bold"" FontSize=""20"" Margin=""0,10,0,8""/>
<TextBlock Name=""source"" Style=""{StaticResource P}"" FontSize=""13""/>
<Border Height=""1"" Background=""#334152"" Margin=""0,14,0,0""/>
<TextBlock Style=""{StaticResource H}"" Text=""適配分析""/><TextBlock Name=""why"" Style=""{StaticResource P}""/>
<TextBlock Name=""futureTitle"" Style=""{StaticResource H}"" Text=""可學技能""/><TextBlock Name=""future"" Style=""{StaticResource P}""/>
<TextBlock Style=""{StaticResource H}"" Text=""面試時確認""/><TextBlock Name=""ask"" Style=""{StaticResource P}""/>
<TextBlock Name=""risk"" Style=""{StaticResource P}"" Foreground=""#F4C28D"" Margin=""0,9,0,0""/>
<TextBlock Style=""{StaticResource H}"" Text=""工作內容""/><TextBlock Name=""body"" Style=""{StaticResource P}""/>
<TextBlock Style=""{StaticResource H}"" Text=""評分依據""/><TextBlock Name=""basis"" Style=""{StaticResource P}"" FontSize=""13""/>
</StackPanel></ScrollViewer>
</DockPanel></Grid></Grid></DockPanel></Window>";

 static Window Win;static ListBox Jobs;static TextBox Search;static Button Refresh;
 static TextBlock Status;static int tab;static List<Button> nav=new List<Button>();
 static readonly string[] titles={"成長型正職","輕鬆打工","值得搬家","冷門探索","今日新發現","條件待確認","我的收藏","應徵進度","已隱藏","全部職缺"};
 static T Find<T>(string name) where T:class{return (T)Win.FindName(name);}
 static TextBlock Txt(string name){return Find<TextBlock>(name);}
 static Button Btn(string name){return Find<Button>(name);}
 static Brush ColorOf(string hex){return (Brush)new BrushConverter().ConvertFromString(hex);}
 static Row Current{get{return Jobs.SelectedItem as Row;}}
 static List<Row> Combine(IEnumerable<Job> data){
 var byKey=new Dictionary<string,Row>();var byLink=new Dictionary<string,Row>();
 foreach(Job j in data){
 Row x=Analyze(j,true);if(x==null)continue;Row y;
 string u=j.Link+"|"+Norm(j.Place)+"|"+x.Pt;
 if(byKey.TryGetValue(x.Key,out y)||(Safe(j.Link)&&byLink.TryGetValue(u,out y))){
 if((y.Reason!=""&&x.Reason=="")||(y.Reason==x.Reason&&((y.Check&&!x.Check)||(y.Check==x.Check&&y.UnknownEdu&&!x.UnknownEdu)))){foreach(var item in y.Urls)x.Urls[item.Key]=item.Value;x.Key=y.Key;byKey[y.Key]=x;y=x;}
 if(Safe(j.Link)){y.Urls[j.Link]=j.Source;byLink[u]=y;}
 }else{byKey[x.Key]=x;if(Safe(j.Link))byLink[u]=x;}
 }
 return byKey.Values.OrderByDescending(x=>x.Score).ThenByDescending(x=>x.J.Seen).ThenBy(x=>x.Name).ToList();
 }
 static void Reload(){
 rows=Combine(raw.Concat(p.Manual));bool dirty=false;
 foreach(Row r in rows)if(r.Reason==""&&!p.First.ContainsKey(r.Key)){p.First[r.Key]=Day();dirty=true;}
 if(dirty)Save();Render();
 }
 static bool Blocked(Row r){return p.Hidden.ContainsKey(r.Key)||p.Block.Contains(Norm(r.Company));}
 static bool Matches(Row r){
 if(tab==9)return true;
 if(tab==8)return Blocked(r);
 if(Blocked(r))return false;
 if(tab==6)return p.Stars.Contains(r.Key);
 if(tab==7)return p.Stages.ContainsKey(r.Key);
 if(p.Stages.ContainsKey(r.Key))return false;
 if(r.Reason!="")return false;
 if(tab==5)return r.Check||r.UnknownEdu;
 if(r.Check)return false;
 if(tab==0)return !r.Pt&&!r.Far;
 if(tab==1)return r.Pt;
 if(tab==2)return r.Far;
 if(tab==3)return !r.Pt&&!p.Stars.Contains(r.Key);
 return p.First.ContainsKey(r.Key)&&p.First[r.Key]==Day();
 }
 static void Render(){
 string old=Current==null?"":Current.Key;string q=Norm(Search.Text);
 var all=new List<Row>(rows);
 if(tab>=6&&tab<=8){
 var keys=new HashSet<string>(rows.Select(x=>x.Key));
 foreach(var v in p.Archive)if(!keys.Contains(v.Key)){var r=Analyze(v.Value,true);if(r!=null){r.Key=v.Key;r.Risk="歷史紀錄，請確認職缺仍開放。 "+r.Risk;all.Add(r);}}
 }
 IEnumerable<Row> valid=all.Where(r=>Matches(r)&&(q==""||Norm(r.Name+r.Company+r.J.Place+r.J.Body).Contains(q)));
 if(tab==3)valid=valid.OrderBy(x=>(x.Key+Day()).GetHashCode()).GroupBy(x=>x.Topic).Select(x=>x.First()).Take(5);
 var list=valid.ToList();
 Txt("heading").Text=titles[tab];Txt("count").Text=list.Count+" 筆";
 Txt("hint").Text=new[]{"不限學歷優先　·　月薪 "+p.Salary.ToString("N0")+" 起　·　成長優先","排班、精神負荷和時薪獨立評分","外縣市　·　有興趣與培訓線索，至少 70 分","每日輪選最多 5 種職務方向","今天首次取得的合格職缺","薪資或學歷需要向雇主確認","含歷史收藏，請回原站確認","點右下角選單更新面試進度","可解除職缺隱藏或公司封鎖","合併重複後的全部資料，含不符條件與已隱藏項目"}[tab];
 Jobs.ItemsSource=list;
 if(list.Count>0){Jobs.SelectedItem=list.FirstOrDefault(x=>x.Key==old)??list[0];Jobs.ScrollIntoView(Current);}
 Details();
 }
 static void Details(){
 Row r=Current;Find<DockPanel>("detail").Visibility=r==null?Visibility.Collapsed:Visibility.Visible;
 Txt("empty").Visibility=r==null?Visibility.Visible:Visibility.Collapsed;
 if(r==null){Txt("empty").Text=busy?"正在更新職缺…\n有資料時會自動顯示。":"此分類暫無符合的職缺。\n可查看「全部職缺」及「篩選統計」，確認取得的資料和未推薦原因。";return;}
 Txt("topic").Text=(r.Reason!=""?"未推薦 · ":r.Check?"薪資待確認 · ":r.UnknownEdu?"學歷待確認 · ":"")+r.Topic+"　·　適合度 "+r.Score+" / 100"+(r.Remote?"　·　全遠端":"");
 Txt("name").Text=r.Name;Txt("company").Text=r.Company+"　·　"+r.J.Place;
 Txt("pay").Text=r.Readable;
 Txt("source").Text=String.Join("  /  ",r.Urls.Values.Distinct())+"　"+(r.J.Edu==""?"學歷未註明":r.J.Edu)+"　取得 "+r.J.Seen;
 Txt("why").Text=(r.Reason==""?"":"未列入推薦 • "+r.Reason+"\n")+(Blocked(r)?"已隱藏或封鎖\n":"")+r.Why;Txt("futureTitle").Text=r.Pt?"保留創業時間":"可學技能與可能出路";Txt("future").Text=r.Future;
 Txt("ask").Text=r.Ask;Txt("risk").Text=r.Risk;Txt("body").Text=r.J.Body==""?"請查看原職缺。":r.J.Body;
 Txt("basis").Text=r.Basis+"\n分數依職缺文字估算，工作強度與管理方式請面談確認。";
 Btn("star").Content=p.Stars.Contains(r.Key)?"★ 已收藏":"☆ 收藏";
 Btn("hide").Content=Blocked(r)?"解除隱藏":"不感興趣";
 Btn("stage").Content=p.Stages.ContainsKey(r.Key)?p.Stages[r.Key]+" ▾":"應徵進度 ▾";
 Btn("open").IsEnabled=r.Urls.Count>0;Btn("open").Content=r.Urls.Count>1?"查看原職缺 ▾":"查看原職缺 ↗";
 Find<ScrollViewer>("scroll").ScrollToTop();
 }
 static void Popup(Button anchor,IEnumerable<string> choices,Action<string> click){
 var menu=new ContextMenu{PlacementTarget=anchor,Placement=PlacementMode.Bottom};
 foreach(string s in choices){string key=s;var item=new MenuItem{Header=s};item.Click+=delegate{click(key);};menu.Items.Add(item);}
 menu.IsOpen=true;
 }
 static void Visit(string u){if(!Safe(u))return;try{Process.Start(new ProcessStartInfo(u){UseShellExecute=true});}catch(Exception e){MessageBox.Show(e.Message);}}
 static void Commit(Row r){p.Archive[r.Key]=r.J;Save();Reload();}
 static void OpenOriginal(){
 Row r=Current;if(r==null||r.Urls.Count==0)return;
 if(r.Urls.Count==1){Visit(r.Urls.Keys.First());return;}
 var options=r.Urls.Select((v,i)=>new{label=(i+1)+"　"+v.Value+"　"+new Uri(v.Key).Host,link=v.Key}).ToList();
 Popup(Btn("open"),options.Select(x=>x.label),s=>Visit(options.First(x=>x.label==s).link));
 }
 static void Hide(){
 Row r=Current;if(r==null)return;
 if(Blocked(r)){p.Hidden.Remove(r.Key);p.Block.Remove(Norm(r.Company));Commit(r);return;}
 Popup(Btn("hide"),new[]{"太無聊","太趕","薪水太低","太遠","排班不合","缺乏成長","社交太多","產業不合","封鎖公司"},v=>{if(v=="封鎖公司")p.Block.Add(Norm(r.Company));else p.Hidden[r.Key]=v;Commit(r);});
 }
 static void Stage(){
 Row r=Current;if(r==null)return;
 Popup(Btn("stage"),new[]{"未應徵","已應徵","面試","錄取","未錄取","婉拒"},v=>{if(v=="未應徵")p.Stages.Remove(r.Key);else p.Stages[r.Key]=v;Commit(r);});
 }
 static void Go(int n){
 tab=n;for(int i=0;i<nav.Count;i++){nav[i].Background=i==n?ColorOf("#183B37"):Brushes.Transparent;nav[i].Foreground=i==n?ColorOf("#76E9C7"):ColorOf("#D1DAE6");}
 Search.Clear();Render();
 }
 static string Result(Row r){
 if(Blocked(r))return "已隱藏或封鎖";
 if(p.Stages.ContainsKey(r.Key))return "已進入應徵流程";
 if(r.Reason!="")return r.Reason;
 if(r.Check)return "薪資待確認";
 return r.Pt?"輕鬆打工":r.Far?"值得搬家":"成長型正職";
 }
 static void Report(){
 var b=new StringBuilder();
 b.AppendLine(busy?"本輪尚在更新，部分數字可能來自快取。":"本輪讀取結果（括號為成功批次）");
 lock(states)foreach(string st in states.Values)b.AppendLine(st);
 b.AppendLine("\n目前的七日快取與手動匯入");
 foreach(var g in raw.Concat(p.Manual).GroupBy(x=>x.Source)){
 var unique=g.GroupBy(x=>Safe(x.Link)?x.Link:x.Company+"|"+x.Place+"|"+x.Name).Count();
 b.AppendLine(g.Key+"　讀取 "+g.Count()+"　相異連結 "+unique);
 }
 int total=raw.Count+p.Manual.Count;
 b.AppendLine("合計 "+total+"　合併或無效 "+(total-rows.Count)+"　剩餘 "+rows.Count);
 b.AppendLine("\n去重後分流（每筆只計第一個原因）");
 foreach(var g in rows.GroupBy(Result).OrderByDescending(x=>x.Count()))b.AppendLine(g.Key+"　"+g.Count());
 b.AppendLine("\n未註明學歷的候選 "+rows.Count(r=>r.UnknownEdu&&r.Reason==""&&!r.Check)+" 筆仍可推薦，另標示待確認。");
 b.AppendLine("本表不套用搜尋框，選「全部職缺」可逐筆檢查。");
 MessageBox.Show(Win,b.ToString(),"JobRadar • 篩選統計");
 }
 static void Settings(){
 var window=new Window{Owner=Win,Title="JobRadar  ·  設定與匯入",Width=610,Height=650,WindowStartupLocation=WindowStartupLocation.CenterOwner,Background=Win.Background,Foreground=Win.Foreground,FontFamily=Win.FontFamily,FontSize=15};
 window.Resources=Win.Resources;
 var stack=new StackPanel{Margin=new Thickness(22)};
 window.Content=new ScrollViewer{Content=stack,VerticalScrollBarVisibility=ScrollBarVisibility.Auto};
 Action<string> label=s=>stack.Children.Add(new TextBlock{Text=s,TextWrapping=TextWrapping.Wrap,Margin=new Thickness(0,12,0,6),LineHeight=23});
 Func<string,TextBox> field=s=>{var box=new TextBox{Text=s};stack.Children.Add(box);return box;};
 label("正職月薪下限（至少 30,000）");var salary=field(p.Salary.ToString());
 label("兼職時薪下限（0 表示不另設）");var hour=field(p.Hour.ToString());
 label("興趣關鍵字，以空格分隔");var interest=field(p.Interests);
 label("貼上其他平台職缺，每行一筆，請用 | 分隔。\n職稱 | 公司 | 所在縣市區 | 月薪32000 或 時薪220 | 學歷不拘 | 網址 | 工作內容 | 兼職或正職");
 var paste=field("");paste.AcceptsReturn=true;paste.TextWrapping=TextWrapping.Wrap;paste.Height=95;paste.VerticalScrollBarVisibility=ScrollBarVisibility.Auto;
 var panel=new WrapPanel{Margin=new Thickness(0,14,0,0)};stack.Children.Add(panel);
 var apply=new Button{Content="儲存與匯入"};panel.Children.Add(apply);
 var clear=new Button{Content="清除手動資料 ("+p.Manual.Count+")",Margin=new Thickness(8,0,0,0)};panel.Children.Add(clear);
 clear.Click+=delegate{if(MessageBox.Show("確定清除手動匯入的職缺？收藏與應徵紀錄會保留。","JobRadar",MessageBoxButton.YesNo)==MessageBoxResult.Yes){p.Manual.Clear();Save();Reload();window.Close();}};
 apply.Click+=delegate{
 var temp=new List<Job>();
 foreach(var line in paste.Text.Split('\n')){
 if(String.IsNullOrWhiteSpace(line))continue;
 var v=line.Split('|','｜').Select(x=>x.Trim()).ToArray();
 if(v.Length!=8||!Safe(v[5])||v[0]==""||v[1]==""){MessageBox.Show("請確認每筆有八個欄位，網址需為 http 或 https。");return;}
 temp.Add(new Job{Name=v[0],Company=v[1],Place=v[2],Pay=v[3],Min=Number(v[3]),Edu=v[4],Link=v[5],Body=v[6],Kind=v[7],Source="手動匯入",Seen=Day()});
 }
 p.Salary=Math.Max(Number(salary.Text),30000);p.Hour=Number(hour.Text);p.Interests=interest.Text;p.Manual.AddRange(temp);Save();Reload();window.Close();
 };
 label("適用萬華、中正、大安、大同、板橋、中和、永和、三重及全遠端。打工的通勤分依行政區粗估。\n各站僅抽樣，失敗保留 7 天快取。台灣就業通資料由勞動部勞動力發展署提供，依政府資料開放授權條款第 1 版使用。其他平台為實驗性讀取。\n本機紀錄位置 "+root);
 window.ShowDialog();
 }

 static void Init(){
 Win=(Window)XamlReader.Parse(Xaml);
 Jobs=Find<ListBox>("jobs");Search=Find<TextBox>("search");Refresh=Btn("refresh");Status=Txt("status");
 var panel=Find<StackPanel>("nav");string[] icons={"◇","◷","⌂","✧","＋","?","☆","▤","×","▦"};
 for(int i=0;i<titles.Length;i++){
 int n=i;Button b=new Button{Content=icons[i]+"　"+titles[i],HorizontalContentAlignment=HorizontalAlignment.Left,BorderBrush=Brushes.Transparent,Margin=new Thickness(0,(i==4||i==6)?14:2,0,2)};
 b.Click+=delegate{Go(n);};nav.Add(b);if(i==9)panel.Children.Insert(0,b);else panel.Children.Add(b);
 }
 Btn("open").Click+=delegate{OpenOriginal();};Btn("hide").Click+=delegate{Hide();};Btn("stage").Click+=delegate{Stage();};
 Btn("star").Click+=delegate{Row r=Current;if(r==null)return;if(!p.Stars.Remove(r.Key))p.Stars.Add(r.Key);Commit(r);};
 Btn("report").Click+=delegate{Report();};Btn("settings").Click+=delegate{Settings();};Refresh.Click+=delegate{Update();};
 Jobs.SelectionChanged+=delegate{Details();};
 Search.TextChanged+=delegate{Render();};
 Search.ToolTip="輸入職稱、公司、技能或地點";
 Win.PreviewKeyDown+=delegate(object owner,KeyEventArgs e){if(e.Key==Key.F5)Update();if(e.Key==Key.F&&Keyboard.Modifiers==ModifierKeys.Control)Search.Focus();};
 Go(0);
 }
 static void Assert(bool value,string what){if(!value)throw new Exception("檢查失敗 "+what);}
 static void CheckInputs(){
 string c="OCCU_DESC,WK_TYPE,C1,N1,C2,N2,COUNT,STOP_DATE,JOB_DETAIL,CITYNAME,EXPERIENCE,WKTIME,SALARYCD,NT_L,NT_U,EDGRDESC,URL_QUERY,COMPNAME\r\n場地管理,兼職,,,,,2,,\"租借,盤點\r\n固定班\",台北市萬華區,,,時薪,215,230,,https://example.org/job,測試公司";
 var jobs=Parse("就業通",c);
 Assert(jobs.Count==1&&jobs[0].Min==215&&jobs[0].Body.Contains("固定班"),"CSV 跨行");
 var missing=Analyze(jobs[0],false);
 Assert(missing!=null&&missing.Pt&&!missing.Check&&missing.UnknownEdu,"學歷未填保留");
 var t=Cards("1111","<a href='/job/123/?mid=searchlist'>場地管理工讀</a><a href='/corp/111/'>星河公司｜服務業</a><span>台北市萬華區</span><b>時薪 210元</b>學歷不拘");
 Assert(t.Count==1&&t[0].Min==210&&t[0].Company=="星河公司","1111 清單");
 var u=Cards("518","<a href='https://www.518.com.tw/job-abc123.html'>租借兼職</a><a href='/company-xyz.html'>星河公司</a>時薪 220 至 280 元 新北市-板橋區 學歷不拘");
 Assert(u.Count==1&&u[0].Max==280&&u[0].Place=="新北市板橋區","518 清單");
 var v=Cards("104","<a href='//www.104.com.tw/job/abc123'>市場研究助理</a><a href='/company/xyz'>星河公司</a>月薪 32,000 至 40,000 元 台北市中正區 學歷不拘");
 Assert(v.Count==1&&v[0].Min==32000,"104 清單");
 Assert(Queries()["518"].Any(q=>q.Contains("-P-2"))&&Queries()["1111"].Any(q=>q.Contains("page=2")),"翻頁");
 }
 static void StorageTest(){
 if(!Regex.IsMatch(new DirectoryInfo(root.TrimEnd('\\')).Name,@"^\.jr-[a-f0-9]{32}$"))return;
 string parent=Path.Combine(root,"sample"),legacy=Path.Combine(parent,"Desktop2");
 Directory.CreateDirectory(legacy);
 string sample=Path.Combine(legacy,"profile.json"),page=Path.Combine(legacy,"feed-104-0.json"),other=Path.Combine(legacy,"unrelated.txt");
 var data=new Profile();data.Stars.Add("demo");data.Stages["demo"]="應徵";data.Archive["demo"]=new Job{Name="職缺測試"};
 WriteFile(sample,data);string original=Hash(sample);
 WriteFile(page,new[]{new Job{Name="職缺測試",Source="104"}});
 File.WriteAllText(other,"untouched");
 Migrate(true);
 Assert(Hash(profile)==original&&p.Stars.Contains("demo")&&p.Stages["demo"]=="應徵"&&p.Archive["demo"].Name=="職缺測試","資料搬移");
 Assert(Cache().Count==1&&Cache()[0].Name=="職缺測試"&&!File.Exists(page)&&!File.Exists(sample),"快取整合");
 Migrate(true);
 Assert(Hash(profile)==original&&Cache().Count==1&&File.ReadAllText(other)=="untouched","重複更新");
 File.Delete(other);Directory.Delete(legacy);Directory.Delete(parent);File.Delete(profile);File.Delete(database);
 p=new Profile();store=new Store();
 }
 static void Test(){
 StorageTest();
 CheckInputs();
 Job j=new Job{Name="市場研究助理",Company="測試公司",Place="新北市板橋區",Body="自主提案 導師培訓 市場研究",Edu="不拘",Min=32000,Pay="月薪",Source="測試",Link="https://example.org/a",Seen=Day()};
 Row first=Analyze(j,false);
 Assert(first!=null&&!first.Pt&&!first.Check,"正職");j.Min=72000;Assert(Analyze(j,false).Score==first.Score,"薪資權重");
 j.Min=29000;Assert(Analyze(j,false)==null,"薪資下限");j.Min=32000;
 j.Place="台中市大安區";Assert(Analyze(j,false).Far,"外縣市");
 j.Place="新北市板橋區";j.Edu="大學";Assert(Analyze(j,false)==null,"學歷");j.Edu="不限";
 var second=JS().Deserialize<Job>(JS().Serialize(j));second.Name="急徵市場研究助理人員";second.Link="https://example.org/b";
 var data=Combine(new Job[]{j,second});Assert(data.Count==1&&data[0].Urls.Count==2,"去重");
 second.Name="場地管理工讀";second.Kind="兼職";second.Pay="時薪";second.Min=220;second.Body="固定班";
 Assert(Analyze(second,false).Pt,"打工");
 second.Body="須全程監看";Assert(Analyze(second,false)==null,"專注壓力");second.Body="固定班";
 Assert(Parse("就業通","<DataList><Data><OCCU_DESC>工作</OCCU_DESC><COMPNAME>公司</COMPNAME></Data></DataList>").Count==1,"XML");
 Assert(Parse("104","{\"data\":[{\"jobName\":\"測試\",\"custName\":\"公司\"}]}").Count==1,"JSON");
 Assert(!Safe("file:///C:/test")&&!Safe("javascript:alert(1)"),"連結");
 Init();rows=Combine(new Job[]{j,second});Go(0);Assert(Current!=null&&Current.Name==j.Name,"正職清單");Go(1);Assert(Current!=null&&Current.Pt,"兼職清單");
 Go(9);Assert(Jobs.Items.Count==2,"全部職缺");Win.ShowInTaskbar=false;Win.ShowActivated=false;Win.Opacity=0;Win.Show();Win.UpdateLayout();Win.Close();
 }
 [STAThread] public static int Main(string[] args){
 bool test=args.Length>0&&args[0]=="--selftest";
 try{
 Regex.CacheSize=192;ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
 var app=new Application();
 if(test){Test();return 0;}
 using(var singleton=new Mutex(false,"Local\\JobRadarTWPortable22")){
 bool acquired=false;
 try{acquired=singleton.WaitOne(0);}catch(AbandonedMutexException){acquired=true;}
 if(!acquired)throw new IOException("請先關閉正在執行的 JobRadar。");
 Migrate();
 if(!File.Exists(profile))WriteFile(profile,p);
 if(args.Length==1&&args[0]=="--prepare")return 0;
 Init();
 var timer=new DispatcherTimer{Interval=TimeSpan.FromHours(4)};timer.Tick+=delegate{Update();};timer.Start();
 Win.ContentRendered+=delegate{if(last==DateTime.MinValue){raw=Cache();Reload();Update();}};
 return app.Run(Win);}
 }catch(Exception e){
 if(test||args.Contains("--prepare"))File.WriteAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"check-error.txt"),e.ToString(),Encoding.UTF8);
 else MessageBox.Show(e.ToString(),"JobRadar 2.2");
 return 1;
 }
 }
}

'@
    [IO.File]::WriteAllText($source,$code,[Text.Encoding]::UTF8)
    Add-Type -AssemblyName System.Drawing
    Add-Type -AssemblyName PresentationFramework
    Add-Type -AssemblyName PresentationCore
    Add-Type -AssemblyName WindowsBase
    Add-Type -AssemblyName System.Xaml
    $b = New-Object System.Drawing.Bitmap 128,128
    $g = [Drawing.Graphics]::FromImage($b)
    $g.SmoothingMode = 'AntiAlias'
    $g.FillEllipse([Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#102635')),1,1,126,126)
    $mint = [Drawing.ColorTranslator]::FromHtml('#65EAC7')
    $pen = [Drawing.Pen]::new($mint,7)
    $g.DrawArc($pen,19,19,90,90,-17,307)
    $g.DrawArc($pen,40,40,48,48,-17,307)
    $g.DrawLine($pen,64,64,103,25)
    $g.FillEllipse([Drawing.Brushes]::White,54,54,20,20)
    $g.FillEllipse([Drawing.SolidBrush]::new($mint),96,18,14,14)
    $ico = [Drawing.Icon]::FromHandle($b.GetHicon())
    $outStream = [IO.File]::Create($iconFile)
    try { $ico.Save($outStream) } finally { $outStream.Dispose() }
    $g.Dispose()
    $b.Dispose()
    $compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
    if (!(Test-Path -LiteralPath $compiler)) { $compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319\csc.exe' }
    if (!(Test-Path -LiteralPath $compiler)) { throw 'Microsoft .NET Framework 4.x compiler was not found.' }
    $options = @('/nologo','/codepage:65001','/optimize+','/target:winexe','/platform:anycpu',"/out:$program","/win32icon:$iconFile",'/r:System.Core.dll','/r:System.Web.Extensions.dll','/r:System.Xml.Linq.dll','/r:System.Xml.dll','/r:Microsoft.VisualBasic.dll')
    foreach ($assembly in @([System.Windows.Window].Assembly,[System.Windows.Media.Brush].Assembly,[System.Windows.Threading.Dispatcher].Assembly,[System.Xaml.XamlReader].Assembly)) {
        $options += ('/r:' + $assembly.Location)
    }
    $options += $source
    Write-Host '2/3   Compiling JobRadar.exe...'
    $log = & $compiler @options
    if ($LASTEXITCODE -ne 0) { throw ($log -join [Environment]::NewLine) }
    Write-Host '3/3   Checking window, filters, job sources and duplicate matching...'
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = $program
    $info.Arguments = '--selftest'
    $info.UseShellExecute = $false
    $test = [System.Diagnostics.Process]::Start($info)
    if (!$test.WaitForExit(45000)) { throw 'Startup check timed out.' }
    if ($test.ExitCode -ne 0) {
        $errorFile = Join-Path $workDir 'check-error.txt'
        if (Test-Path -LiteralPath $errorFile) { throw [IO.File]::ReadAllText($errorFile) }
        throw ('Startup check failed. Code ' + $test.ExitCode)
    }
    $prior=Join-Path $workDir 'previous.exe'
    $had=[IO.File]::Exists($target)
    if ($had) { [IO.File]::Replace($program,$target,$prior) } else { [IO.File]::Move($program,$target) }
    try {
        $prepare=Start-Process -FilePath $target -ArgumentList '--prepare' -Wait -PassThru -WindowStyle Hidden
        if($prepare.ExitCode -ne 0){throw 'Migration failed. Older versions retained.'}
    } catch {
        if ($had) { [IO.File]::Replace($prior,$target,(Join-Path $workDir 'failed.exe')) } else { [IO.File]::Delete($target) }
        throw
    }
    if ($inputFile -ne $update) {
        $next=Join-Path $workDir 'next.cmd'
        [IO.File]::Copy($inputFile,$next)
        if ([IO.File]::Exists($update)) { [IO.File]::Replace($next,$update,(Join-Path $workDir 'old.cmd')) } else { [IO.File]::Move($next,$update) }
    }
    foreach ($entry in $old) { [IO.File]::Delete($entry) }
    if([IO.File]::Exists($prior)){[IO.File]::Delete($prior)}
    Write-Host ('Ready: '+$target) -ForegroundColor Green
} finally {
    $sample=Join-Path $workDir 'sample'
    $legacy=Join-Path $sample 'Desktop2'
    if ([IO.Directory]::Exists($legacy)){
        foreach ($n in @('profile.json','feed-104-0.json','unrelated.txt')){[IO.File]::Delete((Join-Path $legacy $n))}
        if (![IO.Directory]::GetFileSystemEntries($legacy).Length){[IO.Directory]::Delete($legacy,$false)}
    }
    if ([IO.Directory]::Exists($sample) -and ![IO.Directory]::GetFileSystemEntries($sample).Length){[IO.Directory]::Delete($sample,$false)}
    foreach ($n in @('jobs.db','old.cmd','failed.exe','Radar.cs','Radar.ico','JobRadar.exe','check-error.txt','next.cmd','profile.json')) {
        $tmp=Join-Path $workDir $n
        if ([IO.File]::Exists($tmp)){[IO.File]::Delete($tmp)}
    }
    if (![IO.Directory]::GetFileSystemEntries($workDir).Length){[IO.Directory]::Delete($workDir,$false)}
}
if ($env:JR_BUILD_ONLY -ne '1') { Start-Process -FilePath $target }