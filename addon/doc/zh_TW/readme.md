# Invisinote

Invisinote 是一個 NVDA 附加元件，讓您不必離開目前正在使用的程式就能閱讀純文字筆記。
它不會開啟任何視窗，焦點也不會移動：筆記會載入記憶體中，完全以鍵盤手勢瀏覽，
您所在的程式仍保有焦點。

## 開始使用

1. 開啟 NVDA 設定對話框，並選擇 **Invisinote** 類別。
2. 新增一個或多個存放筆記的資料夾，以及要讀取的副檔名（預設為 `txt`）。
3. 按下 NVDA+ALT+N 載入目前資料夾中的筆記，NVDA 會報出找到幾則筆記。
4. 以 NVDA+ALT+U 和 NVDA+ALT+O 在筆記之間移動，再用下列手勢逐行、逐字詞
   或逐字元閱讀。

筆記會依檔名排序讀取。再次載入（NVDA+ALT+N）即可取得之後新增或修改的檔案。

## 手勢

### 資料夾與筆記

* NVDA+ALT+P：在檔案總管中開啟目前資料夾
* NVDA+ALT+F：以預設程式開啟目前筆記
* NVDA+ALT+\[：上一個資料夾
* NVDA+ALT+]：下一個資料夾
* NVDA+ALT+N：載入目前資料夾中的筆記
* NVDA+ALT+U：上一則筆記
* NVDA+ALT+O：下一則筆記

### 閱讀

* NVDA+ALT+SHIFT+A：朗讀整則筆記
* NVDA+ALT+I：上一行
* NVDA+ALT+K：下一行
* NVDA+ALT+J：上一個字詞
* NVDA+ALT+L：下一個字詞
* NVDA+ALT+,：上一個字元
* NVDA+ALT+.：下一個字元
* NVDA+ALT+H：行首
* NVDA+ALT+'：行尾
* NVDA+ALT+Space：開啟或關閉 Markdown 導覽（見下方）

### Markdown 導覽

NVDA+ALT+Space 會開啟 Markdown 導覽。開啟期間，無論您在哪個程式中，
都可以用單一按鍵在目前筆記的 Markdown 元素之間跳躍。各指令及其辨識方式與
Markdown Navigator 附加元件完全相同。字母或數字加按 Shift 則改為往回跳。

* H：下一個標題
* 1 到 6：下一個該層級的標題
* I：下一個清單項目
* L：下一個清單（包含巢狀清單）
* T：下一個表格
* Q：下一個引用區塊
* C：下一個程式碼區塊或行內程式碼
* S：下一個分隔線（`---`、`***`）
* X：下一個核取方塊（`- [ ]`、`- [x]`）
* K：下一個連結（`[文字](網址)`）
* G：下一個圖片
* B：下一段粗體文字
* E：下一段斜體文字
* D：下一段刪除線文字
* F：下一個註腳
* M：下一個數學式
* 逗號：移至目前清單、表格或引用區塊之後的那一行；Shift+逗號：移至其第一行
* 在連結上按空白鍵或 Enter：開啟連結。指向標題錨點（`#名稱`）的連結會跳至該標題；
  網址（`http` 或 `https`）會以瀏覽器開啟。為了安全起見，指向檔案、程式或其他項目的連結
  一律不會開啟，這點與 Markdown Navigator 不同。不在連結上時，空白鍵與 Enter 照常運作。
* NVDA+K：報讀目前位置的連結指向何處。不在連結上時，會執行 NVDA 本身的指令。

在 Markdown 表格中：

* Ctrl+Alt+左或右方向鍵：同一列的上一個或下一個儲存格
* Ctrl+Alt+上或下方向鍵：上方或下方的儲存格
* Ctrl+Alt+Home 或 End：該列的第一個或最後一個儲存格
* Ctrl+Alt+Page Up 或 Page Down：該欄的第一個或最後一個儲存格
* NVDA+Ctrl+Alt+左方向鍵：朗讀目前這一列
* NVDA+Ctrl+Alt+上方向鍵：朗讀目前這一欄
* NVDA+Ctrl+Alt+右方向鍵：從目前儲存格朗讀至該列結尾
* NVDA+Ctrl+Alt+下方向鍵：從目前儲存格朗讀至該欄結尾

導覽模式開啟時，若不在 Markdown 表格中，這些按鍵會說「不在表格中」。

標題、清單、表格等整行元素會原封不動地讀出該行，例如 `## Setup steps`。
連結、粗體等行內元素只會讀出元素本身。到達筆記結尾時會聽到例如「沒有下一個標題」，
位置則保持不變。跳躍會從目前位置之後開始搜尋，因此若要到達筆記第一行的元素，
請先移過它，再按 Shift 加該按鍵。

導覽模式開啟期間，只要 NVDA 的「在文件中限製所有非命令手勢」設定（瀏覽模式設定）為開啟，
其他任何輸入的字元都會以嗶聲阻擋，不會傳到您所在的程式，
包括其他附加元件或網頁瀏覽模式所使用的按鍵。Escape 與所有 NVDA+ALT 指令則一律照常運作。

移至其他筆記時，Markdown 導覽會保持開啟。再按一次 NVDA+ALT+Space、
移至其他資料夾或重新載入筆記（NVDA+ALT+N）時會關閉；若勾選下方的設定，
焦點移至其他視窗或控制項時也會關閉。若 NVDA 的「以音效表示焦點模式與瀏覽模式」
設定為開啟，開啟時會聽到 NVDA 的瀏覽模式音效，關閉時會聽到焦點模式音效；
否則 NVDA 會說「Markdown 導覽開啟」或「Markdown 導覽關閉」。

Markdown 導覽以 Cary-rowen 的
[Markdown Navigator](https://github.com/cary-rowen/markdownNavigator) 附加元件為基礎，
依 GNU GPL 授權。

### 複製

* NVDA+ALT+A：複製整則筆記
* NVDA+ALT+;：複製目前這一行
* NVDA+ALT+F9：在目前位置設定選取起點
* NVDA+ALT+F10：設定選取終點；連按兩次即複製選取內容
* NVDA+ALT+BACKSPACE：清除選取標記

### 編碼

* NVDA+ALT+E：切換至下一個筆記編碼
* NVDA+ALT+SHIFT+E：切換至上一個筆記編碼
* NVDA+ALT+B：切換語音與點字輸出或僅點字輸出

移至其他筆記會重設行、字詞與字元位置；在行之間移動會重設字詞與字元位置；
任何非選取的移動指令都會清除選取標記。

## 設定

設定位於 NVDA 設定對話框中的 **Invisinote** 類別。
NVDA 的「輸入手勢」對話框中，invisinote 類別下有「開啟 Invisinote 設定」指令，
可直接跳至該類別；若您想要專屬快速鍵，可在此自行指派。

* **資料夾** — Invisinote 讀取筆記的資料夾。可用 NVDA+ALT+\[ 和 NVDA+ALT+]
  在這些資料夾之間移動。
* **檔案類型** — 視為筆記的副檔名，例如 `txt` 或 `md`。
* **僅點字** — Invisinote 的所有訊息只顯示在點字顯示器上，不會朗讀，
  讓筆記內容不會出現在螢幕分享與錄影中。訊息會保留在顯示器上，直到您的下一個動作。
  也可用 NVDA+ALT+B 切換。
  在僅點字模式下，以 NVDA+ALT+F 開啟的程式標題仍會由 NVDA 朗讀。
* **焦點移動時關閉 Markdown 導覽** — 預設為勾選。勾選時，焦點一移至其他視窗或控制項，
  Markdown 導覽就會關閉。取消勾選時，會保持開啟，直到您再按一次 NVDA+ALT+Space。
* **循環編碼** — NVDA+ALT+E 和 NVDA+ALT+SHIFT+E 會依序切換的編碼。
  取消勾選您用不到的編碼，可讓循環更精簡。若目前使用的編碼被取消勾選，
  Invisinote 會改用仍啟用的第一個編碼。

可用的編碼有 UTF-8、UTF-8 with BOM、Big5（繁體中文）、GB18030（簡體中文）、
Windows-1252 與 Latin-1。若筆記無法以目前編碼解碼，會改以 Latin-1 重新讀取，
確保閱讀不會直接失敗。

## 專案資訊

Invisinote 是開放原始碼的 NVDA 附加元件，採用 GNU GPL v2 授權。

* 儲存庫：<https://github.com/ClippyCat/invisinote>
* 作者：ClippyCat
* 問題回報與功能建議：<https://github.com/ClippyCat/invisinote/issues>

本附加元件以 SCons 建置；建置與開發說明請見儲存庫中的 `CLAUDE.md`。
歡迎貢獻與翻譯 — 新語言請放在 `addon/locale/<lang>/LC_MESSAGES/nvda.po`。
