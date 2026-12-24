// Firebase web config. These are public client identifiers (not secrets); access is restricted
// by HTTP referrer in Google Cloud Console and by firestore.rules.
const firebaseConfig = {
  apiKey:            "AIzaSyAmxtYhWSjT1SfqxEyavwVmR0cZQ3MfV3E",
  authDomain:        "japanese-flashcards-sync.firebaseapp.com",
  projectId:         "japanese-flashcards-sync",
  storageBucket:     "japanese-flashcards-sync.firebasestorage.app",
  messagingSenderId: "156325457880",
  appId:             "1:156325457880:web:b7bcda32fc685bea814cad"
};

// Firebase is loaded lazily so the cards still work if the CDN is blocked or offline.
let fb = null;
async function loadFirebase(){
  const base = "https://www.gstatic.com/firebasejs/10.12.2/";
  const [appM, authM, fsM] = await Promise.all([
    import(base + "firebase-app.js"),
    import(base + "firebase-auth.js"),
    import(base + "firebase-firestore.js")
  ]);
  const app = appM.initializeApp(firebaseConfig);
  let db;
  try {
    db = fsM.initializeFirestore(app, { localCache: fsM.persistentLocalCache({ tabManager: fsM.persistentMultipleTabManager() }) });
  } catch(e){
    console.warn("Offline persistence unavailable, using memory cache", e);
    db = fsM.getFirestore(app);
  }
  fb = { auth: authM.getAuth(app), db, ...authM, ...fsM };
}

// localStorage can throw (blocked cookies, some private modes); never let that stop the app from starting.
function lsGet(k){ try { return localStorage.getItem(k); } catch(e){ return null; } }
function lsSet(k, v){ try { localStorage.setItem(k, v); } catch(e){} }
function esc(v){ return String(v).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

// ─── Card data ───────────────────────────────────────────────────
const H = [
  {c:"あ",r:"a",g:"Vowels"},{c:"い",r:"i",g:"Vowels"},{c:"う",r:"u",g:"Vowels"},{c:"え",r:"e",g:"Vowels"},{c:"お",r:"o",g:"Vowels"},
  {c:"か",r:"ka",g:"K"},{c:"き",r:"ki",g:"K"},{c:"く",r:"ku",g:"K"},{c:"け",r:"ke",g:"K"},{c:"こ",r:"ko",g:"K"},
  {c:"さ",r:"sa",g:"S"},{c:"し",r:"shi",g:"S"},{c:"す",r:"su",g:"S"},{c:"せ",r:"se",g:"S"},{c:"そ",r:"so",g:"S"},
  {c:"た",r:"ta",g:"T"},{c:"ち",r:"chi",g:"T"},{c:"つ",r:"tsu",g:"T"},{c:"て",r:"te",g:"T"},{c:"と",r:"to",g:"T"},
  {c:"な",r:"na",g:"N"},{c:"に",r:"ni",g:"N"},{c:"ぬ",r:"nu",g:"N"},{c:"ね",r:"ne",g:"N"},{c:"の",r:"no",g:"N"},
  {c:"は",r:"ha",g:"H"},{c:"ひ",r:"hi",g:"H"},{c:"ふ",r:"fu",g:"H"},{c:"へ",r:"he",g:"H"},{c:"ほ",r:"ho",g:"H"},
  {c:"ま",r:"ma",g:"M"},{c:"み",r:"mi",g:"M"},{c:"む",r:"mu",g:"M"},{c:"め",r:"me",g:"M"},{c:"も",r:"mo",g:"M"},
  {c:"や",r:"ya",g:"Y"},{c:"ゆ",r:"yu",g:"Y"},{c:"よ",r:"yo",g:"Y"},
  {c:"ら",r:"ra",g:"R"},{c:"り",r:"ri",g:"R"},{c:"る",r:"ru",g:"R"},{c:"れ",r:"re",g:"R"},{c:"ろ",r:"ro",g:"R"},
  {c:"わ",r:"wa",g:"W"},{c:"を",r:"wo",g:"W"},{c:"ん",r:"n",g:"N (solo)"},
  // Voiced (dakuten / handakuten) and combo (yoon) kana
  {c:"が",r:"ga",g:"G",v:1},{c:"ぎ",r:"gi",g:"G",v:1},{c:"ぐ",r:"gu",g:"G",v:1},{c:"げ",r:"ge",g:"G",v:1},{c:"ご",r:"go",g:"G",v:1},
  {c:"ざ",r:"za",g:"Z",v:1},{c:"じ",r:"ji",g:"Z",v:1},{c:"ず",r:"zu",g:"Z",v:1},{c:"ぜ",r:"ze",g:"Z",v:1},{c:"ぞ",r:"zo",g:"Z",v:1},
  {c:"だ",r:"da",g:"D",v:1},{c:"ぢ",r:"ji",g:"D",v:1},{c:"づ",r:"zu",g:"D",v:1},{c:"で",r:"de",g:"D",v:1},{c:"ど",r:"do",g:"D",v:1},
  {c:"ば",r:"ba",g:"B",v:1},{c:"び",r:"bi",g:"B",v:1},{c:"ぶ",r:"bu",g:"B",v:1},{c:"べ",r:"be",g:"B",v:1},{c:"ぼ",r:"bo",g:"B",v:1},
  {c:"ぱ",r:"pa",g:"P",v:1},{c:"ぴ",r:"pi",g:"P",v:1},{c:"ぷ",r:"pu",g:"P",v:1},{c:"ぺ",r:"pe",g:"P",v:1},{c:"ぽ",r:"po",g:"P",v:1},
  {c:"きゃ",r:"kya",g:"KY",y:1},{c:"きゅ",r:"kyu",g:"KY",y:1},{c:"きょ",r:"kyo",g:"KY",y:1},
  {c:"しゃ",r:"sha",g:"SH",y:1},{c:"しゅ",r:"shu",g:"SH",y:1},{c:"しょ",r:"sho",g:"SH",y:1},
  {c:"ちゃ",r:"cha",g:"CH",y:1},{c:"ちゅ",r:"chu",g:"CH",y:1},{c:"ちょ",r:"cho",g:"CH",y:1},
  {c:"にゃ",r:"nya",g:"NY",y:1},{c:"にゅ",r:"nyu",g:"NY",y:1},{c:"にょ",r:"nyo",g:"NY",y:1},
  {c:"ひゃ",r:"hya",g:"HY",y:1},{c:"ひゅ",r:"hyu",g:"HY",y:1},{c:"ひょ",r:"hyo",g:"HY",y:1},
  {c:"みゃ",r:"mya",g:"MY",y:1},{c:"みゅ",r:"myu",g:"MY",y:1},{c:"みょ",r:"myo",g:"MY",y:1},
  {c:"りゃ",r:"rya",g:"RY",y:1},{c:"りゅ",r:"ryu",g:"RY",y:1},{c:"りょ",r:"ryo",g:"RY",y:1},
  {c:"ぎゃ",r:"gya",g:"GY",y:1},{c:"ぎゅ",r:"gyu",g:"GY",y:1},{c:"ぎょ",r:"gyo",g:"GY",y:1},
  {c:"じゃ",r:"ja",g:"J",y:1},{c:"じゅ",r:"ju",g:"J",y:1},{c:"じょ",r:"jo",g:"J",y:1},
  {c:"びゃ",r:"bya",g:"BY",y:1},{c:"びゅ",r:"byu",g:"BY",y:1},{c:"びょ",r:"byo",g:"BY",y:1},
  {c:"ぴゃ",r:"pya",g:"PY",y:1},{c:"ぴゅ",r:"pyu",g:"PY",y:1},{c:"ぴょ",r:"pyo",g:"PY",y:1}
];
const K = [
  {c:"ア",r:"a",g:"Vowels"},{c:"イ",r:"i",g:"Vowels"},{c:"ウ",r:"u",g:"Vowels"},{c:"エ",r:"e",g:"Vowels"},{c:"オ",r:"o",g:"Vowels"},
  {c:"カ",r:"ka",g:"K"},{c:"キ",r:"ki",g:"K"},{c:"ク",r:"ku",g:"K"},{c:"ケ",r:"ke",g:"K"},{c:"コ",r:"ko",g:"K"},
  {c:"サ",r:"sa",g:"S"},{c:"シ",r:"shi",g:"S"},{c:"ス",r:"su",g:"S"},{c:"セ",r:"se",g:"S"},{c:"ソ",r:"so",g:"S"},
  {c:"タ",r:"ta",g:"T"},{c:"チ",r:"chi",g:"T"},{c:"ツ",r:"tsu",g:"T"},{c:"テ",r:"te",g:"T"},{c:"ト",r:"to",g:"T"},
  {c:"ナ",r:"na",g:"N"},{c:"ニ",r:"ni",g:"N"},{c:"ヌ",r:"nu",g:"N"},{c:"ネ",r:"ne",g:"N"},{c:"ノ",r:"no",g:"N"},
  {c:"ハ",r:"ha",g:"H"},{c:"ヒ",r:"hi",g:"H"},{c:"フ",r:"fu",g:"H"},{c:"ヘ",r:"he",g:"H"},{c:"ホ",r:"ho",g:"H"},
  {c:"マ",r:"ma",g:"M"},{c:"ミ",r:"mi",g:"M"},{c:"ム",r:"mu",g:"M"},{c:"メ",r:"me",g:"M"},{c:"モ",r:"mo",g:"M"},
  {c:"ヤ",r:"ya",g:"Y"},{c:"ユ",r:"yu",g:"Y"},{c:"ヨ",r:"yo",g:"Y"},
  {c:"ラ",r:"ra",g:"R"},{c:"リ",r:"ri",g:"R"},{c:"ル",r:"ru",g:"R"},{c:"レ",r:"re",g:"R"},{c:"ロ",r:"ro",g:"R"},
  {c:"ワ",r:"wa",g:"W"},{c:"ヲ",r:"wo",g:"W"},{c:"ン",r:"n",g:"N (solo)"},
  // Voiced (dakuten / handakuten) and combo (yoon) kana
  {c:"ガ",r:"ga",g:"G",v:1},{c:"ギ",r:"gi",g:"G",v:1},{c:"グ",r:"gu",g:"G",v:1},{c:"ゲ",r:"ge",g:"G",v:1},{c:"ゴ",r:"go",g:"G",v:1},
  {c:"ザ",r:"za",g:"Z",v:1},{c:"ジ",r:"ji",g:"Z",v:1},{c:"ズ",r:"zu",g:"Z",v:1},{c:"ゼ",r:"ze",g:"Z",v:1},{c:"ゾ",r:"zo",g:"Z",v:1},
  {c:"ダ",r:"da",g:"D",v:1},{c:"ヂ",r:"ji",g:"D",v:1},{c:"ヅ",r:"zu",g:"D",v:1},{c:"デ",r:"de",g:"D",v:1},{c:"ド",r:"do",g:"D",v:1},
  {c:"バ",r:"ba",g:"B",v:1},{c:"ビ",r:"bi",g:"B",v:1},{c:"ブ",r:"bu",g:"B",v:1},{c:"ベ",r:"be",g:"B",v:1},{c:"ボ",r:"bo",g:"B",v:1},
  {c:"パ",r:"pa",g:"P",v:1},{c:"ピ",r:"pi",g:"P",v:1},{c:"プ",r:"pu",g:"P",v:1},{c:"ペ",r:"pe",g:"P",v:1},{c:"ポ",r:"po",g:"P",v:1},
  {c:"キャ",r:"kya",g:"KY",y:1},{c:"キュ",r:"kyu",g:"KY",y:1},{c:"キョ",r:"kyo",g:"KY",y:1},
  {c:"シャ",r:"sha",g:"SH",y:1},{c:"シュ",r:"shu",g:"SH",y:1},{c:"ショ",r:"sho",g:"SH",y:1},
  {c:"チャ",r:"cha",g:"CH",y:1},{c:"チュ",r:"chu",g:"CH",y:1},{c:"チョ",r:"cho",g:"CH",y:1},
  {c:"ニャ",r:"nya",g:"NY",y:1},{c:"ニュ",r:"nyu",g:"NY",y:1},{c:"ニョ",r:"nyo",g:"NY",y:1},
  {c:"ヒャ",r:"hya",g:"HY",y:1},{c:"ヒュ",r:"hyu",g:"HY",y:1},{c:"ヒョ",r:"hyo",g:"HY",y:1},
  {c:"ミャ",r:"mya",g:"MY",y:1},{c:"ミュ",r:"myu",g:"MY",y:1},{c:"ミョ",r:"myo",g:"MY",y:1},
  {c:"リャ",r:"rya",g:"RY",y:1},{c:"リュ",r:"ryu",g:"RY",y:1},{c:"リョ",r:"ryo",g:"RY",y:1},
  {c:"ギャ",r:"gya",g:"GY",y:1},{c:"ギュ",r:"gyu",g:"GY",y:1},{c:"ギョ",r:"gyo",g:"GY",y:1},
  {c:"ジャ",r:"ja",g:"J",y:1},{c:"ジュ",r:"ju",g:"J",y:1},{c:"ジョ",r:"jo",g:"J",y:1},
  {c:"ビャ",r:"bya",g:"BY",y:1},{c:"ビュ",r:"byu",g:"BY",y:1},{c:"ビョ",r:"byo",g:"BY",y:1},
  {c:"ピャ",r:"pya",g:"PY",y:1},{c:"ピュ",r:"pyu",g:"PY",y:1},{c:"ピョ",r:"pyo",g:"PY",y:1}
];
const N = [
  {c:"一",r:"ichi",g:"Ones",n:"1"},{c:"二",r:"ni",g:"Ones",n:"2"},{c:"三",r:"san",g:"Ones",n:"3"},
  {c:"四",r:"yon",g:"Ones",n:"4"},{c:"五",r:"go",g:"Ones",n:"5"},{c:"六",r:"roku",g:"Ones",n:"6"},
  {c:"七",r:"nana",g:"Ones",n:"7"},{c:"八",r:"hachi",g:"Ones",n:"8"},{c:"九",r:"kyuu",g:"Ones",n:"9"},
  {c:"十",r:"juu",g:"Tens",n:"10"},
  {c:"百",r:"hyaku",g:"Hundreds",n:"100"},
  {c:"千",r:"sen",g:"Thousands",n:"1000"}
];
const KJ = [
  // Nature & Elements
  {c:"日",r:"nichi, hi · sun/day",g:"Nature"},
  {c:"月",r:"tsuki, getsu · moon/month",g:"Nature"},
  {c:"木",r:"ki, moku · tree/wood",g:"Nature"},
  {c:"水",r:"mizu, sui · water",g:"Nature"},
  {c:"火",r:"hi, ka · fire",g:"Nature"},
  {c:"土",r:"tsuchi, to · soil/earth",g:"Nature"},
  {c:"金",r:"kane, kin · gold/money",g:"Nature"},
  {c:"天",r:"ten, ama · heaven/sky",g:"Nature"},
  {c:"空",r:"sora, kuu · sky/empty",g:"Nature"},
  {c:"雨",r:"ame, u · rain",g:"Nature"},
  {c:"山",r:"yama, san · mountain",g:"Nature"},
  {c:"川",r:"kawa, sen · river",g:"Nature"},
  {c:"田",r:"ta, den · rice field",g:"Nature"},
  // People & Body
  {c:"人",r:"hito, jin · person",g:"People"},
  {c:"女",r:"onna, jo · woman",g:"People"},
  {c:"男",r:"otoko, dan · man",g:"People"},
  {c:"子",r:"ko, shi · child",g:"People"},
  {c:"目",r:"me, moku · eye",g:"Body"},
  {c:"口",r:"kuchi, kou · mouth",g:"Body"},
  {c:"手",r:"te, shu · hand",g:"Body"},
  {c:"足",r:"ashi, soku · foot/leg",g:"Body"},
  // Time & Directions
  {c:"年",r:"toshi, nen · year",g:"Time"},
  {c:"上",r:"ue, jou · up/above",g:"Directions"},
  {c:"下",r:"shita, ka · down/below",g:"Directions"},
  {c:"中",r:"naka, chuu · inside/middle",g:"Directions"},
  {c:"大",r:"oo, dai · big",g:"Concepts"},
  {c:"小",r:"chii, shou · small",g:"Concepts"},
  {c:"左",r:"hidari, sa · left",g:"Directions"},
  {c:"右",r:"migi, u · right",g:"Directions"},
  {c:"東",r:"higashi, tou · east",g:"Directions"},
  {c:"西",r:"nishi, sei · west",g:"Directions"},
  {c:"南",r:"minami, nan · south",g:"Directions"},
  {c:"北",r:"kita, hoku · north",g:"Directions"},
  // Daily Life & Actions
  {c:"本",r:"hon, moto · book/origin",g:"Daily Life"},
  {c:"生",r:"nama, sei · life/birth",g:"Daily Life"},
  {c:"先",r:"saki, sen · ahead/previous",g:"Daily Life"},
  {c:"学",r:"manabu, gaku · study",g:"Daily Life"},
  {c:"校",r:"kou · school",g:"Daily Life"},
  {c:"車",r:"kuruma, sha · car/wheel",g:"Daily Life"},
  {c:"電",r:"den · electricity",g:"Daily Life"},
  {c:"食",r:"taberu, shoku · eat/food",g:"Actions"},
  {c:"見",r:"miru, ken · see/look",g:"Actions"}
];

const KANJI_EMOJIS = {
  "日":"☀️","月":"🌙","木":"🌳","水":"💧","火":"🔥","土":"🪴","金":"🪙","天":"☁️","空":"🌌","雨":"🌧️",
  "山":"⛰️","川":"🌊","田":"🌾","人":"👤","女":"👩","男":"👨","子":"👶","目":"👁️","口":"👄","手":"✋",
  "足":"🦶","年":"📅","上":"⬆️","下":"⬇️","中":"🎯","大":"🐘","小":"🐭","左":"⬅️","右":"➡️",
  "東":"🌅","西":"🌇","南":"🏝️","北":"❄️","本":"📖","生":"🌱","先":"⏩","学":"🎓","校":"🏫","車":"🚗",
  "電":"⚡","食":"🍱","見":"👀"
};

// "Washi & Sumi" palette. bg/light are the page paper (constant across decks);
// accent is the deck colour used for badges, pills, chips and glyph tints, picked
// to stay legible on the card surface in each theme.
const PAPER_LIGHT = "#F7F2EA", PAPER_DARK = "#101018";
const COLORS_LIGHT = {
  hiragana: { bg:PAPER_LIGHT, light:PAPER_LIGHT, accent:"#CF3B25" },
  katakana: { bg:PAPER_LIGHT, light:PAPER_LIGHT, accent:"#2C3E7B" },
  both:     { bg:PAPER_LIGHT, light:PAPER_LIGHT, accent:"#7A3E8E" },
  numbers:  { bg:PAPER_LIGHT, light:PAPER_LIGHT, accent:"#9A5B00" },
  kanji:    { bg:PAPER_LIGHT, light:PAPER_LIGHT, accent:"#23764F" }
};
const COLORS_DARK = {
  hiragana: { bg:PAPER_DARK, light:PAPER_DARK, accent:"#FF7B62" },
  katakana: { bg:PAPER_DARK, light:PAPER_DARK, accent:"#93A4FF" },
  both:     { bg:PAPER_DARK, light:PAPER_DARK, accent:"#D9A2EC" },
  numbers:  { bg:PAPER_DARK, light:PAPER_DARK, accent:"#F2B45E" },
  kanji:    { bg:PAPER_DARK, light:PAPER_DARK, accent:"#4FD08E" }
};

// ─── Language (English / 日本語) ────────────────────────────────────
// UI text only: the kana, romaji and kanji meanings on the cards are unchanged.
const I18N = {
  en: {
    "brand":"Flash Cards", "doc.title":"Japanese Flashcards",
    "mode.learn":"Learn", "mode.revision":"Revision",
    "deck.hiragana":"Hiragana", "deck.katakana":"Katakana", "deck.both":"Both", "deck.numbers":"Numbers", "deck.kanji":"Kanji",
    "deck.both.title":"Hiragana & Katakana",
    "hint.tap":"Tap to reveal pronunciation", "hint.swipe":"← Swipe left / right to navigate →", "hint.kbd":"← → Navigate  ·  Space / ↑↓ Flip",
    "mark":"Mark Known", "marked":"Known", "grid":"Grid", "shuffle":"Shuffle", "reset":"Reset",
    "prev":"Previous card", "next":"Next card", "speak":"Play pronunciation",
    "badge.pron":"Pronunciation", "badge.meaning":"Meaning & Reading", "badge.select":"Select Correct Answer", "badge.numbers":"Numbers",
    "known.label":"{n} known · {p}%", "streak":"{n} streak", "due":"{n} due", "dueOnly":"Due only ({n})", "mastered":"Mastered",
    "due.title":"Show only cards due for review",
    "footer.made":"Made with", "footer.by":"by",
    "login.title":"Save your progress", "login.desc":"Sign in to sync your \"Known\" cards across all your devices automatically.",
    "login.google":"Continue with Google", "login.skip":"Skip for now (no sync)",
    "reset.title":"Reset {deck} Progress?", "reset.desc":"This will clear all marked \"Known\" cards in the {deck} deck. This action cannot be undone.",
    "cancel":"Cancel", "kbd.title":"Keyboard Shortcuts", "kbd.close":"Got it!",
    "kbd.flip":"Flip card", "kbd.nav":"Previous / Next card", "kbd.quiz":"Select quiz option", "kbd.mark":"Mark / Unmark Known",
    "kbd.grid":"Open Grid Progress Chart", "kbd.sound":"Play pronunciation", "kbd.help":"Toggle shortcut guide",
    "grid.title":"{deck} Progress Chart", "grid.all":"All", "grid.known":"Mastered", "grid.todo":"To learn", "grid.close":"Close",
    "grid.stats":"{n} / {total} mastered · {p}%", "grid.empty":"No characters match this filter.",
    "grid.tile.mastered":"Mastered", "grid.tile.todo":"Not yet mastered", "grid.tile.current":"Current card",
    "side.decks":"Decks", "side.today":"Today", "side.due":"cards due for review", "side.review":"Review due cards",
    "side.overall":"mastered overall", "side.of":"{n} of {total} cards", "side.streak":"quiz streak",
    "acct.menu":"Account menu", "acct.signin":"Sign in to sync", "acct.signout":"Sign out",
    "acct.on":"Cloud Sync Active ({who})", "acct.off":"Offline / Signed Out (Tap to sign in and sync)",
    "theme.toDark":"Switch to dark mode", "theme.toLight":"Switch to light mode",
    "sound.mute":"Mute sound FX", "sound.unmute":"Enable sound FX", "kbd.btn":"Keyboard Shortcuts (?)",
    "lang.switch":"日本語に切り替え", "lang.btn":"日",
    "toast.soundOn":"Sound enabled", "toast.soundOff":"Sound muted", "toast.streak":"{n} Quiz Streak!",
    "toast.mastered":"{deck} Mastered!", "toast.shuffled":"Deck shuffled", "toast.unshuffled":"Original order restored",
    "toast.resetDone":"{deck} progress reset", "toast.syncDown":"Sync is unavailable right now",
    "toast.dueOn":"Showing cards due for review", "toast.dueOff":"Showing the full deck",
    "g.Vowels":"Vowels", "g.Nature":"Nature", "g.Ones":"Ones", "g.Directions":"Directions", "g.Daily Life":"Daily Life", "g.People":"People",
    "g.Body":"Body", "g.Concepts":"Concepts", "g.Actions":"Actions", "g.Time":"Time", "g.Thousands":"Thousands", "g.Tens":"Tens", "g.Hundreds":"Hundreds"
  },
  ja: {
    "brand":"かなカード", "doc.title":"日本語フラッシュカード",
    "mode.learn":"学習", "mode.revision":"復習",
    "deck.hiragana":"ひらがな", "deck.katakana":"カタカナ", "deck.both":"両方", "deck.numbers":"数字", "deck.kanji":"漢字",
    "deck.both.title":"ひらがな・カタカナ",
    "hint.tap":"タップして発音を表示", "hint.swipe":"← 左右にスワイプで移動 →", "hint.kbd":"← → 移動  ·  Space / ↑↓ めくる",
    "mark":"覚えた", "marked":"習得済み", "grid":"一覧", "shuffle":"シャッフル", "reset":"リセット",
    "prev":"前のカード", "next":"次のカード", "speak":"発音を再生",
    "badge.pron":"発音", "badge.meaning":"意味と読み", "badge.select":"正しい答えを選ぼう", "badge.numbers":"数字",
    "known.label":"習得 {n}個 · {p}%", "streak":"{n}連続", "due":"復習 {n}件", "dueOnly":"復習のみ（{n}）", "mastered":"マスター",
    "due.title":"復習が必要なカードだけを表示",
    "footer.made":"心を込めて", "footer.by":"制作",
    "login.title":"進捗を保存", "login.desc":"ログインすると「覚えた」カードがすべての端末で自動的に同期されます。",
    "login.google":"Googleで続ける", "login.skip":"今はスキップ（同期なし）",
    "reset.title":"{deck}の進捗をリセット？", "reset.desc":"{deck}デッキの「覚えた」カードがすべて消去されます。この操作は元に戻せません。",
    "cancel":"キャンセル", "kbd.title":"キーボードショートカット", "kbd.close":"OK！",
    "kbd.flip":"カードをめくる", "kbd.nav":"前 / 次のカード", "kbd.quiz":"クイズの選択肢を選ぶ", "kbd.mark":"覚えた / 解除",
    "kbd.grid":"進捗一覧を開く", "kbd.sound":"発音を再生", "kbd.help":"ショートカット表示の切り替え",
    "grid.title":"{deck} 進捗一覧", "grid.all":"すべて", "grid.known":"習得済み", "grid.todo":"未習得", "grid.close":"閉じる",
    "grid.stats":"{n} / {total} 習得 · {p}%", "grid.empty":"この条件に合う文字はありません。",
    "grid.tile.mastered":"習得済み", "grid.tile.todo":"未習得", "grid.tile.current":"現在のカード",
    "side.decks":"デッキ", "side.today":"今日", "side.due":"件が復習待ち", "side.review":"復習をはじめる",
    "side.overall":"全体の習得率", "side.of":"{total}枚中 {n}枚", "side.streak":"クイズ連続正解",
    "acct.menu":"アカウントメニュー", "acct.signin":"ログインして同期", "acct.signout":"ログアウト",
    "acct.on":"クラウド同期オン（{who}）", "acct.off":"オフライン / 未ログイン（タップしてログイン）",
    "theme.toDark":"ダークモードに切り替え", "theme.toLight":"ライトモードに切り替え",
    "sound.mute":"効果音をミュート", "sound.unmute":"効果音をオン", "kbd.btn":"キーボードショートカット（？）",
    "lang.switch":"Switch to English", "lang.btn":"EN",
    "toast.soundOn":"効果音オン", "toast.soundOff":"効果音オフ", "toast.streak":"クイズ {n}連続正解！",
    "toast.mastered":"{deck}をマスター！", "toast.shuffled":"シャッフルしました", "toast.unshuffled":"元の順番に戻しました",
    "toast.resetDone":"{deck}の進捗をリセットしました", "toast.syncDown":"現在、同期を利用できません",
    "toast.dueOn":"復習が必要なカードを表示中", "toast.dueOff":"全カードを表示中",
    "g.Vowels":"母音", "g.Nature":"自然", "g.Ones":"一の位", "g.Directions":"方角", "g.Daily Life":"日常", "g.People":"人",
    "g.Body":"体", "g.Concepts":"概念", "g.Actions":"動作", "g.Time":"時", "g.Thousands":"千", "g.Tens":"十の位", "g.Hundreds":"百"
  }
};

// Strings added with the study tools (goal, mistakes, typing, writing, progress & settings).
Object.assign(I18N.en, {
  "acct.signoutConfirm":"Sign out? Your progress stays in your account and is removed from this device.",
  "acct.signoutFail":"Couldn't save your progress to the cloud, so you're still signed in. Try again when online.",
  "acct.signedOut":"Signed out. This device is clear.",
  "footer.privacy":"Privacy",
  "badge.again":"Not quite. Try another", "badge.right":"Correct!", "badge.rightRetry":"Got it", "badge.answer":"Answer", "badge.type":"Type the answer",
  "type.ph.kana":"Type the romaji", "type.ph.kanji":"Type a reading or meaning", "type.check":"Check", "type.skip":"Show answer",
  "type.wrong":"Not quite. Try again.", "type.hint":"Hint: starts with “{l}”", "type.answer":"Answer: {a}",
  "write":"Write", "prog":"Progress", "kbd.write":"Writing practice",
  "miss.chip":"Mistakes ({n})", "miss.only":"Mistakes only ({n})", "miss.title":"Review only the cards you missed",
  "toast.missOn":"Reviewing your mistakes", "toast.missOff":"Showing the full deck", "toast.auto":"{c} mastered automatically",
  "stats.title":"Progress & settings", "stats.cards":"{n} / {goal} cards today", "stats.acc":"{p}% correct first try",
  "stats.accNone":"No quiz answers yet today", "stats.days":"{n}-day streak", "stats.confused":"Most confused",
  "stats.none":"No mistakes yet. Nice!", "stats.miss":"×{n}", "stats.review":"Review mistakes ({n})", "stats.settings":"Settings",
  "set.goal":"Daily goal (cards)", "set.qtype":"Quiz type", "set.pace":"Review pace",
  "qt.choice":"Choices", "qt.typing":"Typing", "qt.mixed":"Mixed",
  "pace.intense":"Intensive", "pace.standard":"Standard", "pace.relaxed":"Relaxed",
  "done.title":"Done for today!", "done.desc":"You studied {n} cards today.", "done.more":"Keep going", "done.stats":"See progress",
  "write.title":"Write {c}", "write.animate":"Show strokes", "write.guide":"Guide", "write.clear":"Clear", "write.close":"Close",
  "write.credit":"Stroke data: KanjiVG (CC BY-SA 3.0)", "write.loading":"Loading stroke data…",
  "write.missing":"No stroke data for this character.", "write.hint":"Draw with your finger or mouse. “Show strokes” replays the order.",
  "side.goal":"cards today", "side.days":"day streak",
  "grid.basic":"Basic", "grid.voiced":"Voiced & semi-voiced", "grid.combo":"Combos",
  "g.G":"Voiced G", "g.Z":"Voiced Z", "g.D":"Voiced D", "g.B":"Voiced B", "g.P":"Semi-voiced P",
  "g.KY":"Combo KY", "g.SH":"Combo SH", "g.CH":"Combo CH", "g.NY":"Combo NY", "g.HY":"Combo HY", "g.MY":"Combo MY",
  "g.RY":"Combo RY", "g.GY":"Combo GY", "g.J":"Combo J", "g.BY":"Combo BY", "g.PY":"Combo PY"
});
Object.assign(I18N.ja, {
  "acct.signoutConfirm":"ログアウトしますか？進捗はアカウントに保存され、この端末からは削除されます。",
  "acct.signoutFail":"進捗をクラウドに保存できなかったため、ログインしたままです。オンラインで再度お試しください。",
  "acct.signedOut":"ログアウトしました。この端末の記録を消去しました。",
  "footer.privacy":"プライバシー",
  "badge.again":"おしい！ほかの答えを選ぼう", "badge.right":"正解！", "badge.rightRetry":"正解です", "badge.answer":"答え", "badge.type":"答えを入力しよう",
  "type.ph.kana":"ローマ字で入力", "type.ph.kanji":"読みか意味を入力", "type.check":"確認", "type.skip":"答えを見る",
  "type.wrong":"違います。もう一度。", "type.hint":"ヒント：「{l}」から始まります", "type.answer":"答え：{a}",
  "write":"書く", "prog":"進捗", "kbd.write":"書き取り練習",
  "miss.chip":"間違い {n}件", "miss.only":"間違いのみ（{n}）", "miss.title":"間違えたカードだけを復習",
  "toast.missOn":"間違えたカードを復習中", "toast.missOff":"全カードを表示中", "toast.auto":"「{c}」を自動で習得済みにしました",
  "stats.title":"進捗と設定", "stats.cards":"今日 {n} / {goal} 枚", "stats.acc":"初回正解率 {p}%",
  "stats.accNone":"今日はまだクイズに回答していません", "stats.days":"{n}日連続", "stats.confused":"よく間違えるカード",
  "stats.none":"まだ間違いはありません。いい調子！", "stats.miss":"{n}回", "stats.review":"間違いを復習（{n}）", "stats.settings":"設定",
  "set.goal":"1日の目標（枚）", "set.qtype":"クイズの形式", "set.pace":"復習ペース",
  "qt.choice":"選択", "qt.typing":"入力", "qt.mixed":"ミックス",
  "pace.intense":"集中", "pace.standard":"標準", "pace.relaxed":"ゆったり",
  "done.title":"今日の目標を達成！", "done.desc":"今日は{n}枚を学習しました。", "done.more":"続ける", "done.stats":"進捗を見る",
  "write.title":"「{c}」を書く", "write.animate":"筆順を見る", "write.guide":"お手本", "write.clear":"消す", "write.close":"閉じる",
  "write.credit":"筆順データ：KanjiVG（CC BY-SA 3.0）", "write.loading":"筆順データを読み込み中…",
  "write.missing":"この文字の筆順データがありません。", "write.hint":"指かマウスで書いてみましょう。「筆順を見る」で書き順を確認できます。",
  "side.goal":"今日の学習枚数", "side.days":"連続日数",
  "grid.basic":"清音", "grid.voiced":"濁音・半濁音", "grid.combo":"拗音",
  "g.G":"濁音 が行", "g.Z":"濁音 ざ行", "g.D":"濁音 だ行", "g.B":"濁音 ば行", "g.P":"半濁音 ぱ行",
  "g.KY":"拗音 き", "g.SH":"拗音 し", "g.CH":"拗音 ち", "g.NY":"拗音 に", "g.HY":"拗音 ひ", "g.MY":"拗音 み",
  "g.RY":"拗音 り", "g.GY":"拗音 ぎ", "g.J":"拗音 じ", "g.BY":"拗音 び", "g.PY":"拗音 ぴ"
});

let lang = "en";
try { lang = localStorage.getItem("kana-lang") === "ja" ? "ja" : "en"; } catch(e){}
function t(key, vars){
  let str = (I18N[lang] && I18N[lang][key]) || I18N.en[key] || key;
  if(vars) for(const k in vars) str = str.split("{"+k+"}").join(vars[k]);
  return str;
}
function applyStaticI18n(){
  document.documentElement.setAttribute("lang", lang === "ja" ? "ja" : "en");
  document.title = t("doc.title");
  document.querySelectorAll("[data-i18n]").forEach(el => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-title]").forEach(el => { el.title = t(el.dataset.i18nTitle); });
  document.querySelectorAll("[data-i18n-aria]").forEach(el => { el.setAttribute("aria-label", t(el.dataset.i18nAria)); });
  const lb = document.getElementById("lang-toggle-btn");
  if(lb){ lb.textContent = t("lang.btn"); lb.setAttribute("aria-label", t("lang.switch")); lb.title = t("lang.switch"); }
}

// ─── Theme (light/dark) ────────────────────────────────────────────
const themeToggleBtn = document.getElementById("theme-toggle-btn");
let theme = document.documentElement.getAttribute("data-theme") || "light";

const ICON_MOON = '<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" stroke="none"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
const ICON_SUN  = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>';

function applyTheme(){
  document.documentElement.setAttribute("data-theme", theme);
  themeToggleBtn.setAttribute("aria-label", theme === "dark" ? t("theme.toLight") : t("theme.toDark"));
  themeToggleBtn.title = themeToggleBtn.getAttribute("aria-label");
  // The button previews the destination theme: moon while in light mode, sun while in dark mode.
  themeToggleBtn.innerHTML = theme === "dark" ? ICON_SUN : ICON_MOON;
}
function softSwap(cls){ // brief class so colours/text cross-fade instead of snapping
  const el = document.documentElement; el.classList.add(cls);
  setTimeout(()=>el.classList.remove(cls), 420);
}
themeToggleBtn.addEventListener("click", ()=>{
  softSwap("theme-anim");
  theme = theme === "dark" ? "light" : "dark";
  try { localStorage.setItem("kana-theme", theme); } catch(e){}
  applyTheme();
  render();
});
applyTheme();

// ─── Sound FX Engine (Web Audio API) ──────────────────────────────
const soundToggleBtn = document.getElementById("sound-toggle-btn");
let soundEnabled = (lsGet("kana-sound") || "on") === "on";
let audioCtx = null;

const ICON_SOUND_ON = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>';
const ICON_SOUND_OFF = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="1" y1="1" x2="23" y2="23"/><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/></svg>';

function updateSoundUI(){
  soundToggleBtn.innerHTML = soundEnabled ? ICON_SOUND_ON : ICON_SOUND_OFF;
  soundToggleBtn.title = soundEnabled ? t("sound.mute") : t("sound.unmute");
  soundToggleBtn.setAttribute("aria-label", soundToggleBtn.title);
}
soundToggleBtn.addEventListener("click", ()=>{
  soundEnabled = !soundEnabled;
  try { localStorage.setItem("kana-sound", soundEnabled ? "on" : "off"); } catch(e){}
  updateSoundUI();
  showToast(soundEnabled ? t("toast.soundOn") : t("toast.soundOff"), soundEnabled ? "🔊" : "🔇");
});
updateSoundUI();

function playFX(type) {
  if (!soundEnabled) return;
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === "suspended") audioCtx.resume();

    const now = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.connect(gain);
    gain.connect(audioCtx.destination);

    if (type === "flip") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(140, now);
      osc.frequency.exponentialRampToValueAtTime(60, now + 0.04);
      gain.gain.setValueAtTime(0.12, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.04);
      osc.start(now); osc.stop(now + 0.04);
    } else if (type === "correct") {
      osc.type = "triangle";
      osc.frequency.setValueAtTime(523.25, now);
      osc.frequency.setValueAtTime(659.25, now + 0.08);
      gain.gain.setValueAtTime(0.15, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
      osc.start(now); osc.stop(now + 0.22);
    } else if (type === "incorrect") {
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(180, now);
      osc.frequency.linearRampToValueAtTime(110, now + 0.15);
      gain.gain.setValueAtTime(0.12, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
      osc.start(now); osc.stop(now + 0.15);
    }
  } catch(e){}
}

// ─── Toast System ────────────────────────────────────────────────
const toastContainer = document.getElementById("toast-container");
function showToast(message, icon = "") {
  const toast = document.createElement("div");
  toast.className = "toast-pill";
  if (icon) { const i = document.createElement("span"); i.textContent = icon; toast.appendChild(i); }
  const m = document.createElement("span"); m.textContent = message; toast.appendChild(m);
  toastContainer.appendChild(toast);
  setTimeout(() => {
    toast.classList.add("toast-out");
    setTimeout(() => toast.remove(), 250);
  }, 2200);
}

// ─── Confetti Fireworks Engine ────────────────────────────────────
const confettiCanvas = document.getElementById("confetti-canvas");
const confettiCtx = confettiCanvas.getContext("2d");
let confettiParticles = [];
let confettiAnimationId = null;

function resizeConfetti() {
  confettiCanvas.width = window.innerWidth;
  confettiCanvas.height = window.innerHeight;
}
window.addEventListener("resize", resizeConfetti);
resizeConfetti();

function triggerConfetti() {
  const colors = ["#2ecc71", "#e74c3c", "#3498db", "#f1c40f", "#9b59b6", "#e67e22"];
  for (let i = 0; i < 75; i++) {
    confettiParticles.push({
      x: confettiCanvas.width / 2 + (Math.random() * 80 - 40),
      y: confettiCanvas.height / 2 + (Math.random() * 40 - 20),
      vx: (Math.random() - 0.5) * 12,
      vy: Math.random() * -12 - 4,
      size: Math.random() * 7 + 4,
      color: colors[Math.floor(Math.random() * colors.length)],
      alpha: 1,
      rotation: Math.random() * Math.PI * 2,
      vRot: (Math.random() - 0.5) * 0.2
    });
  }
  if (!confettiAnimationId) animateConfetti();
}

function animateConfetti() {
  confettiCtx.clearRect(0, 0, confettiCanvas.width, confettiCanvas.height);
  confettiParticles.forEach(p => {
    p.x += p.vx; p.y += p.vy; p.vy += 0.35;
    p.alpha -= 0.015; p.rotation += p.vRot;
    confettiCtx.save();
    confettiCtx.globalAlpha = Math.max(0, p.alpha);
    confettiCtx.translate(p.x, p.y);
    confettiCtx.rotate(p.rotation);
    confettiCtx.fillStyle = p.color;
    confettiCtx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size);
    confettiCtx.restore();
  });
  // Filter after drawing: splicing inside forEach would skip the particle after each removal.
  confettiParticles = confettiParticles.filter(p => p.alpha > 0 && p.y <= confettiCanvas.height);
  if (confettiParticles.length > 0) {
    confettiAnimationId = requestAnimationFrame(animateConfetti);
  } else {
    confettiAnimationId = null;
    confettiCtx.clearRect(0, 0, confettiCanvas.width, confettiCanvas.height);
  }
}

// ─── Keyboard Modal Handling ─────────────────────────────────────
const kbdHelpBtn = document.getElementById("kbd-help-btn");
const kbdPrompt = document.getElementById("kbd-prompt");
const kbdCloseBtn = document.getElementById("kbd-close-btn");

kbdHelpBtn.addEventListener("click", () => kbdPrompt.classList.add("visible"));
kbdCloseBtn.addEventListener("click", () => kbdPrompt.classList.remove("visible"));
kbdPrompt.addEventListener("click", (e) => {
  if (e.target === kbdPrompt) kbdPrompt.classList.remove("visible");
});

// ─── State ───────────────────────────────────────────────────────
const LOCAL_STORAGE_KEY = "kana-known-cards";

function loadLocalKnown(){
  try {
    const raw = localStorage.getItem(LOCAL_STORAGE_KEY);
    if(raw){ const a = JSON.parse(raw); if(Array.isArray(a)) return new Set(a.filter(x => typeof x === "string")); }
  } catch(e){ console.warn("Failed to load local known cards", e); }
  return new Set();
}

// kmeta[char] = {k: 1 known | 0 unknown, t: last change time}. The timestamps (including "unknown"
// tombstones) let devices merge by newest change, so a reset or un-mark on one device is not
// undone by a stale copy on another. `known` is always derived from it.
const KMETA_KEY = "kana-known-meta";
function loadLocalKmeta(){
  let meta = {};
  try {
    const raw = localStorage.getItem(KMETA_KEY);
    if(raw){ const o = JSON.parse(raw); if(o && typeof o === "object" && !Array.isArray(o)) meta = o; }
  } catch(e){ console.warn("Failed to load known metadata", e); }
  for(const c of Object.keys(meta)) if(!meta[c] || typeof meta[c] !== "object") delete meta[c];
  for(const c of loadLocalKnown()) if(!meta[c]) meta[c] = { k: 1, t: 0 };
  return meta;
}
function knownFromMeta(meta){ return new Set(Object.keys(meta).filter(c => meta[c] && meta[c].k === 1)); }
function setKnown(ch, on){
  if(on) known.add(ch); else known.delete(ch);
  kmeta[ch] = { k: on ? 1 : 0, t: Date.now() };
}
function mergeKm(a, b){
  const out = {...(a||{})};
  for(const [c, e] of Object.entries(b||{})){
    const cur = out[c];
    if(!cur || (e.t||0) > (cur.t||0) || ((e.t||0) === (cur.t||0) && e.k > cur.k)) out[c] = e;
  }
  return out;
}
function kmFromDoc(d){
  const km = {};
  if(!d) return km;
  for(const c of d.cards || []) km[c] = { k: 1, t: 0 };
  return mergeKm(km, d.km);
}
function sameEntry(a, b){ return !!a && !!b && a.k === b.k && a.t === b.t && a.s === b.s && a.d === b.d; }
function changedEntries(local, remote){
  return Object.fromEntries(Object.entries(local).filter(([c, v]) => !sameEntry(v, (remote||{})[c])));
}

function saveLocalKnown(){
  try {
    localStorage.setItem(LOCAL_STORAGE_KEY, JSON.stringify([...known]));
    localStorage.setItem(KMETA_KEY, JSON.stringify(kmeta));
  } catch(e){ console.warn("Failed to save local known cards", e); }
}

// Spaced repetition (Leitner boxes): srs[char] = {s: box 0-5, d: due timestamp, t: last review}.
// Only quiz answers in Revision mode update it; "known" stays a separate manual flag.
const SRS_KEY = "kana-srs";
const SRS_DAYS = [0, 1, 3, 7, 14, 30];
const SRS_RETRY_MS = 10 * 60 * 1000;
function loadLocalSrs(){
  try {
    const raw = localStorage.getItem(SRS_KEY);
    if(raw){ const o = JSON.parse(raw); if(o && typeof o === "object" && !Array.isArray(o)) return o; }
  } catch(e){ console.warn("Failed to load SRS data", e); }
  return {};
}
function saveLocalSrs(){
  try { localStorage.setItem(SRS_KEY, JSON.stringify(srs)); }
  catch(e){ console.warn("Failed to save SRS data", e); }
}
function mergeSrs(a, b){
  const out = {...(a||{})};
  for(const [c, e] of Object.entries(b||{})){
    if(!out[c] || (e.t||0) > (out[c].t||0)) out[c] = e;
  }
  return out;
}
// Speed matters: a quick correct answer (<= FAST_MS) jumps two boxes, a normal one climbs one,
// and a hesitant one (>= SLOW_MS) holds its box. The "pace" setting stretches or squeezes every interval.
const FAST_MS = 3000, SLOW_MS = 10000;
const PACE = { intense: 0.5, standard: 1, relaxed: 1.6 };
function recordSrs(ch, correct, ms){
  const now = Date.now();
  const prev = srs[ch] ? srs[ch].s : -1;
  const top = SRS_DAYS.length - 1;
  let box = 0;
  if(correct){
    const step = (ms != null && ms <= FAST_MS) ? 2 : (ms != null && ms >= SLOW_MS) ? 0 : 1;
    box = Math.max(0, Math.min(prev + step, top));
  }
  const mult = PACE[settings.pace] || 1;
  const wait = correct ? SRS_DAYS[box] * 86400000 * mult : SRS_RETRY_MS;
  srs[ch] = { s: box, d: now + Math.max(wait, correct ? 3600000 : 0), t: now };
  return srs[ch];
}

// Local-only study preferences and daily bookkeeping.
const SETTINGS_KEY = "kana-settings", DAILY_KEY = "kana-daily", DAYS_KEY = "kana-days", MISS_KEY = "kana-miss";
function readJSON(key, fallback){
  try { const raw = localStorage.getItem(key); if(raw){ const o = JSON.parse(raw); if(o && typeof o === "object") return o; } } catch(e){}
  return fallback;
}
function writeJSON(key, val){ try { localStorage.setItem(key, JSON.stringify(val)); } catch(e){} }
function loadSettings(){
  const s = readJSON(SETTINGS_KEY, {});
  return {
    goal: [10, 20, 50].includes(s.goal) ? s.goal : 20,
    qtype: ["choice", "typing", "mixed"].includes(s.qtype) ? s.qtype : "choice",
    pace: PACE[s.pace] ? s.pace : "standard"
  };
}
let settings = loadSettings();
function saveSettings(){ writeJSON(SETTINGS_KEY, settings); }

function fmtDay(d){ return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); }
function todayStr(){ return fmtDay(new Date()); }
function freshDaily(){ return { d: todayStr(), cards: [], a: 0, r: 0, hit: false }; }
function loadDaily(){
  const o = readJSON(DAILY_KEY, null);
  return (o && o.d === todayStr() && Array.isArray(o.cards)) ? { a: 0, r: 0, hit: false, ...o } : freshDaily();
}
let daily = loadDaily();
let studyDays = (() => { const a = readJSON(DAYS_KEY, []); return Array.isArray(a) ? a : []; })();
let miss = (() => { const m = readJSON(MISS_KEY, {}); return Array.isArray(m) ? {} : m; })(); // { char: { n: total misses, o: 1 while still unresolved, t } }
function dayStreak(){
  const have = new Set(studyDays);
  const d = new Date();
  if(!have.has(fmtDay(d))) d.setDate(d.getDate() - 1);
  let n = 0;
  while(have.has(fmtDay(d))){ n++; d.setDate(d.getDate() - 1); }
  return n;
}
function recordMiss(ch){
  const e = miss[ch] || { n: 0 };
  miss[ch] = { n: (Number(e.n) || 0) + 1, o: 1, t: Date.now() };
  writeJSON(MISS_KEY, miss);
}
function clearMiss(ch){
  if(miss[ch] && miss[ch].o){ miss[ch] = { ...miss[ch], o: 0 }; writeJSON(MISS_KEY, miss); }
}
function isMissed(ch){ return !!(miss[ch] && miss[ch].o); }
function missCountFor(s){ return scriptCards(s).filter(c => isMissed(c.c)).length; }
function isDue(ch){ const e = srs[ch]; return !!e && typeof e.d === "number" && e.d <= Date.now(); }
function scriptCards(s){
  return s==="hiragana"?[...H]:s==="katakana"?[...K]:s==="numbers"?[...N]:s==="kanji"?[...KJ]:[...H,...K];
}
function dueCountFor(s){ return scriptCards(s).filter(c=>isDue(c.c)).length; }

let script="hiragana", deck=[...H], idx=0;
let kmeta=loadLocalKmeta(), known=knownFromMeta(kmeta);
let flipped=false, shuffled=false, animating=false;
let srs=loadLocalSrs(), dueOnly=false, mistakesOnly=false;
let currentUser=null, unsubSnapshot=null, syncEnabled=(lsGet("kana-skip-sync") === "true");

// Mode State & Quiz Engine
let appMode = "learn"; // "learn" | "revision"
let currentQuiz = null; // { options: [{text, isCorrect}], answered: false, selectedIndex: null }
let revisionStreak = 0;
let masteredDecks = new Set();

const modeLearnBtn = document.getElementById("mode-learn-btn");
const modeRevisionBtn = document.getElementById("mode-revision-btn");
const quizContainer = document.getElementById("quiz-container");
const learnBackContent = document.getElementById("learn-back-content");
const backBadge = document.getElementById("back-badge");

// Look-alike groups: wrong answers drawn from these teach the difference that actually trips people up.
const LOOKALIKES = [
  "さち","ぬめ","ねれわ","るろ","はほ","まも","いり","こに","あお","のぬ","きさ","くへ","うつ","そん","ゆや","ふう","おを",
  "シツソン","ノメ","クタ","ケヤ","コユ","ウワ","フワ","ヌス","マム","チテ","ミニ","アマ","ラフ","ナメ","セヒ",
  "日目","日白","人入","大太","大犬","木本","土士","十千","田由","左右","上下","女子","口目","月日","電雨","山川","校学","年生","大天","小少","見目","東西","南北",
  "二三","七十","千十","六八","四五","一二"
];
let confusableMap = null;
function buildConfusables(){
  const map = new Map();
  const link = (a, b) => {
    if (a === b) return;
    if (!map.has(a)) map.set(a, new Set());
    if (!map.has(b)) map.set(b, new Set());
    map.get(a).add(b); map.get(b).add(a);
  };
  LOOKALIKES.forEach(g => { const a = [...g]; a.forEach(x => a.forEach(y => link(x, y))); });
  // Voiced / semi-voiced pairs (か-が, は-ば-ぱ) and combo siblings (きゃ-きゅ-ぎゃ) share a base glyph.
  const kana = [...H, ...K];
  kana.forEach(x => kana.forEach(y => {
    if (x.c === y.c || !!x.y !== !!y.y) return;
    const xs = [...x.c.normalize("NFD")], ys = [...y.c.normalize("NFD")];
    if (xs[0] === ys[0]) link(x.c, y.c);
  }));
  return map;
}
function confusablesOf(ch){
  if (!confusableMap) confusableMap = buildConfusables();
  return confusableMap.has(ch) ? [...confusableMap.get(ch)] : [];
}

function generateQuizOptions(card) {
  const correctText = card.r.toUpperCase();
  const everything = [...H, ...K, ...KJ, ...N];
  const distractors = [];
  const usedTexts = new Set([correctText]);
  const take = list => {
    for (const item of list) {
      const text = item.r.toUpperCase();
      if (!usedTexts.has(text)) {
        usedTexts.add(text);
        distractors.push(text);
        if (distractors.length === 2) return;
      }
    }
  };
  // 1) look-alikes, 2) the rest of the active deck, 3) anything
  take(shuffleArr(confusablesOf(card.c)).map(ch => everything.find(c => c.c === ch)).filter(Boolean));
  if (distractors.length < 2) take(shuffleArr(deck.length >= 3 ? deck : everything));
  if (distractors.length < 2) take(shuffleArr(everything));

  const options = shuffleArr([
    { text: correctText, isCorrect: true },
    ...distractors.map(text => ({ text, isCorrect: false }))
  ]);

  quizSeq++;
  return {
    id: quizSeq, type: pickQuizType(card), options,
    answered: false, selectedIndex: null,
    wrong: [], typedMisses: 0, firstTry: true, gaveUp: false, fresh: null, shownAt: Date.now(), refocus: false
  };
}
let quizSeq = 0;
function pickQuizType(card){
  if (settings.qtype === "typing") return "typing";
  if (settings.qtype === "mixed") return (srs[card.c] && srs[card.c].s >= 1) ? "typing" : "choice";
  return "choice";
}

// Focus the answer box only while the options are actually showing (card flipped); otherwise a hidden
// field would swallow keys such as Space. Touch devices focus after a miss or a tap, never on their own.
function focusTypeInput(q){
  if (!q || q.type !== "typing" || q.answered || !flipped) return;
  const input = quizContainer.querySelector(".type-input");
  if (!input || document.activeElement === input) return;
  if (q.refocus || (window.matchMedia && window.matchMedia("(pointer: fine)").matches)) {
    setTimeout(() => { try { input.focus({ preventScroll: true }); } catch (e) {} }, 60);
  }
}

// ── Typed answers ──
const ROMAJI_ALT = {
  shi:["si"], chi:["ti"], tsu:["tu"], fu:["hu"], ji:["zi","di"], zu:["du"],
  sha:["sya"], shu:["syu"], sho:["syo"], cha:["tya","cya"], chu:["tyu","cyu"], cho:["tyo","cyo"],
  ja:["zya","jya"], ju:["zyu","jyu"], jo:["zyo","jyo"], n:["nn","n'"], wo:["o"]
};
function normAnswer(s){ return String(s).toLowerCase().trim().replace(/\s+/g, " "); }
function acceptedAnswers(card){
  if (card.r.includes("·")) {
    const [read, mean] = card.r.split("·");
    return new Set([...read.split(","), ...mean.split("/")].map(normAnswer).filter(Boolean));
  }
  const base = normAnswer(card.r.split(",")[0]);
  const out = new Set([base, ...(ROMAJI_ALT[base] || [])]);
  if (card.n) out.add(String(card.n));
  return out;
}
function isTypedCorrect(card, text){ return acceptedAnswers(card).has(normAnswer(text)); }
function displayAnswer(card){ return card.r.includes("·") ? card.r.split("·")[1].trim() : card.r.split(",")[0].toUpperCase(); }

// ── Answering ──
// First attempt is what gets graded (spaced repetition, streak, mistakes, daily goal);
// after a miss the learner can keep trying until they find the answer.
function gradeCard(correct){
  const card = deck[idx];
  const ms = Date.now() - currentQuiz.shownAt;
  const entry = recordSrs(card.c, correct, correct ? ms : undefined);
  noteStudy(card.c, correct);
  if (correct) {
    clearMiss(card.c);
    revisionStreak++;
    playFX("correct");
    vibrate(15);
    // A correct streak promotes the card on its own: no tap on "Mark Known" needed.
    if (!known.has(card.c) && entry.s >= 1) {
      setKnown(card.c, true);
      celebrateKnown();
      showToast(t("toast.auto", { c: card.c }), "");
    }
    if (revisionStreak > 0 && revisionStreak % 5 === 0) {
      showToast(t("toast.streak",{n:revisionStreak}), "🔥");
      triggerConfetti();
    }
  } else {
    recordMiss(card.c);
    revisionStreak = 0;
  }
  saveKnown();
}
function registerWrong(token){
  const q = currentQuiz;
  q.wrong.push(token);
  q.fresh = { kind: "wrong", token };
  if (q.firstTry) { q.firstTry = false; gradeCard(false); }
  playFX("incorrect");
  vibrate([30, 40, 30]);
}
function finishQuiz(token){
  const q = currentQuiz;
  q.answered = true; q.selectedIndex = token;
  q.fresh = { kind: "right", token };
  if (q.firstTry) { q.firstTry = false; gradeCard(true); }
  else { playFX("correct"); vibrate(15); }
  render();
}
function selectQuizOption(index) {
  const q = currentQuiz;
  if (!q || q.answered || q.type !== "choice" || q.wrong.includes(index) || !q.options[index]) return;
  if (q.options[index].isCorrect) { finishQuiz(index); return; }
  registerWrong(index);
  render();
}
function submitTyped(text){
  const q = currentQuiz;
  if (!q || q.answered || q.type !== "typing" || !normAnswer(text)) return;
  if (isTypedCorrect(deck[idx], text)) { q.typed = String(text).trim(); finishQuiz("typed"); return; }
  q.typedMisses++;
  q.refocus = true;
  registerWrong("typed" + q.typedMisses);
  render();
}
function giveUpTyped(){
  const q = currentQuiz;
  if (!q || q.answered || q.type !== "typing") return;
  if (q.firstTry) { q.firstTry = false; gradeCard(false); }
  q.answered = true; q.gaveUp = true; q.selectedIndex = "reveal";
  render();
}

function renderQuizUI() {
  if (appMode === "revision") {
    learnBackContent.style.display = "none";
    quizContainer.style.display = "flex";
    backBadge.textContent = t("badge.select");
    
    // Completely remove speaker button in Revision mode
    speakerBack.style.display = "none";
    if (deck[idx].n) backNum.style.display = "inline-flex"; else backNum.style.display = "none";

    if (!currentQuiz) {
      currentQuiz = generateQuizOptions(deck[idx]);
    }
    const q = currentQuiz;
    if (!flipped && !q.answered) q.shownAt = Date.now();   // answer time counts from when the options are actually visible
    backBadge.textContent = q.answered ? t(q.gaveUp ? "badge.answer" : (q.wrong.length ? "badge.rightRetry" : "badge.right"))
      : q.wrong.length ? t("badge.again") : t(q.type === "typing" ? "badge.type" : "badge.select");

    // Rebuild only when something visible changed. Re-rendering for unrelated reasons
    // (e.g. a cloud sync update) must not restart animations or wipe a half-typed answer.
    const sig = [q.id, q.type, q.answered, q.gaveUp, q.wrong.join(","), lang].join("|");
    if (quizContainer.dataset.sig === sig && quizContainer.childElementCount) { focusTypeInput(q); return; }
    quizContainer.dataset.sig = sig;
    quizContainer.innerHTML = "";
    const fresh = q.fresh; q.fresh = null;
    const card = deck[idx];

    if (q.type === "choice") {
      q.options.forEach((opt, index) => {
        const btn = document.createElement("button");
        btn.className = "quiz-option-btn";
        btn.type = "button";
        btn.innerHTML = `<span class="quiz-kbd-badge">${index + 1}</span><span class="quiz-opt-text">${opt.text}</span>`;
        const isWrong = q.wrong.includes(index);
        const isFresh = fresh && fresh.token === index;
        if (q.answered && opt.isCorrect) {
          btn.classList.add("correct"); if (isFresh) btn.classList.add("fx");
          btn.insertAdjacentHTML("beforeend", ICON_OK);
        } else if (isWrong) {
          btn.classList.add("incorrect"); if (isFresh) btn.classList.add("fx");
          btn.insertAdjacentHTML("beforeend", ICON_NO);
        }
        btn.disabled = q.answered || isWrong;
        if (!btn.disabled) btn.addEventListener("click", (e) => { e.stopPropagation(); selectQuizOption(index); });
        quizContainer.appendChild(btn);
      });
    } else {
      const isKanji = card.r.includes("·");
      const done = q.answered;
      const form = document.createElement("form");
      form.className = "type-form"; form.autocomplete = "off"; form.noValidate = true;
      const wrongNow = !done && q.typedMisses > 0;
      const hint = q.typedMisses >= 2 ? t("type.hint", { l: displayAnswer(card).charAt(0).toUpperCase() }) : "";
      form.innerHTML = `
        <div class="type-row${wrongNow ? " incorrect" : ""}${fresh && fresh.kind === "wrong" ? " fx" : ""}${done ? (q.gaveUp ? " incorrect" : " correct") : ""}">
          <input class="type-input" id="type-input" type="text" inputmode="text" autocomplete="off" autocapitalize="none" autocorrect="off" spellcheck="false" enterkeyhint="done"
            placeholder="${t(isKanji ? "type.ph.kanji" : "type.ph.kana")}" aria-label="${t(isKanji ? "type.ph.kanji" : "type.ph.kana")}"${done ? " disabled" : ""}>
          ${done ? (q.gaveUp ? ICON_NO : ICON_OK) : `<button class="type-go" type="submit">${t("type.check")}</button>`}
        </div>
        <div class="type-msg${wrongNow || q.gaveUp ? " bad" : ""}${done && !q.gaveUp ? " good" : ""}" role="status" aria-live="polite">${
          done ? (q.gaveUp ? t("type.answer", { a: displayAnswer(card) }) : "") : wrongNow ? (t("type.wrong") + (hint ? " " + hint : "")) : ""}</div>
        ${done ? "" : `<button class="type-skip" type="button">${t("type.skip")}</button>`}`;
      form.addEventListener("click", e => e.stopPropagation());
      form.addEventListener("submit", e => { e.preventDefault(); submitTyped(form.querySelector(".type-input").value); });
      const skip = form.querySelector(".type-skip");
      if (skip) skip.addEventListener("click", giveUpTyped);
      quizContainer.appendChild(form);
      const input = form.querySelector(".type-input");
      if (done && !q.gaveUp) input.value = q.typed || displayAnswer(card);
      focusTypeInput(q);
    }
  } else {
    // Learn mode
    quizContainer.style.display = "none";
    learnBackContent.style.display = "flex";
    speakerBack.style.display = "flex";
    backBadge.textContent = (script === "kanji" || KANJI_EMOJIS[deck[idx].c]) ? t("badge.meaning") : t("badge.pron");
  }
}

modeLearnBtn.addEventListener("click", () => {
  if (appMode === "learn") return;
  appMode = "learn";
  if(dueOnly || mistakesOnly){ dueOnly = false; mistakesOnly = false; deck = buildDeck(script, shuffled); idx = 0; flipped = false; }
  document.body.classList.remove("mode-revision-active");
  modeLearnBtn.classList.add("active");
  modeRevisionBtn.classList.remove("active");
  currentQuiz = null;
  render();
});

modeRevisionBtn.addEventListener("click", () => {
  if (appMode === "revision") return;
  appMode = "revision";
  document.body.classList.add("mode-revision-active");
  modeRevisionBtn.classList.add("active");
  modeLearnBtn.classList.remove("active");
  currentQuiz = null;
  render();
});

// ─── DOM ─────────────────────────────────────────────────────────
const authBar    = document.getElementById("auth-bar");
const cardScene  = document.getElementById("card-scene");
const cardInner  = document.getElementById("card-inner");
const frontBadge = document.getElementById("front-badge");
const cardFrontFace = document.querySelector(".card-front"), cardBackFace = document.querySelector(".card-back");
const frontChar  = document.getElementById("front-char");
const frontCheck = document.getElementById("front-check");
const backCheck  = document.getElementById("back-check");
const backChar   = document.getElementById("back-char");
const speakerBack  = document.getElementById("speaker-back");
const backNum    = document.getElementById("back-num");
const romajiPill = document.getElementById("romaji-pill");
const posLbl     = document.getElementById("pos-label");
const knownLbl   = document.getElementById("known-label");
const posBar     = document.getElementById("pos-bar");
const knownBar   = document.getElementById("known-bar");
const prevBtn    = document.getElementById("prev-btn");
const nextBtn    = document.getElementById("next-btn");
const markBtn    = document.getElementById("mark-btn");
const shuffleBtn = document.getElementById("shuffle-btn");
const resetBtn   = document.getElementById("reset-btn");
const tabBtns    = document.querySelectorAll(".tab-btn");
const loginPrompt    = document.getElementById("login-prompt");
const googleLoginBtn = document.getElementById("google-login-btn");
const lpSkipBtn      = document.getElementById("lp-skip-btn");
const resetPrompt      = document.getElementById("reset-prompt");
const resetCancelBtn   = document.getElementById("reset-cancel-btn");
const resetConfirmBtn  = document.getElementById("reset-confirm-btn");
const resetModalTitle  = document.getElementById("reset-modal-title");
const resetModalDesc   = document.getElementById("reset-modal-desc");
const gridBtn            = document.getElementById("grid-btn");
const gridPrompt         = document.getElementById("grid-prompt");
const gridCloseBottomBtn = document.getElementById("grid-close-bottom-btn");
const gridMatrix         = document.getElementById("grid-matrix");
const gridModalTitle     = document.getElementById("grid-modal-title");
const gridStatsLabel     = document.getElementById("grid-stats-label");

// ─── Helpers ─────────────────────────────────────────────────────
let gridFilterMode = "all";

function makeGridTile(card, index, showRomaji){
  const isKnown = known.has(card.c);
  const isCurrent = (index === idx);
  const tile = document.createElement("div");
  tile.className = `grid-tile ${isKnown ? "known" : ""} ${isCurrent ? "current-card" : ""}`;

  // Sub-label hint: Number numeral, Kanji English concept hint with Emoji, or Kana romaji
  let subLabel = "";
  if (card.n) {
    subLabel = card.n;
  } else if (KJ.some(k => k.c === card.c)) {
    const emoji = KANJI_EMOJIS[card.c] || "💡";
    const parts = card.r.split("·");
    const meaning = parts.length > 1 ? parts[1].trim() : parts[0].trim();
    subLabel = `${emoji} ${meaning}`;
  } else {
    subLabel = card.r.split(',')[0];
  }

  tile.title = `${card.c}${showRomaji ? ` (${card.r.toUpperCase()})` : ''} - ${isKnown ? t("grid.tile.mastered") : t("grid.tile.todo")}${isCurrent ? ` (${t("grid.tile.current")})` : ""}`;
  tile.innerHTML = `
    ${isKnown ? '<span class="grid-tile-check">✓</span>' : ''}
    <span class="grid-tile-char">${card.c}</span>
    ${showRomaji ? `<span class="grid-tile-romaji">${subLabel}</span>` : ''}
  `;
  tile.setAttribute("role", "button"); tile.tabIndex = 0; tile.setAttribute("aria-label", tile.title);
  tile.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); tile.click(); } });
  tile.addEventListener("click", () => {
    idx = index;
    flipped = false;
    currentQuiz = null;
    render();
    gridPrompt.classList.remove("visible");
    playFX("flip");
  });
  return tile;
}

// Column of a kana inside the classic chart: vowel order a-i-u-e-o (combos: ya-yu-yo); ん sits alone.
function kanaColumn(card, cols){
  if (card.g === "N (solo)") return 0;
  const i = (cols === 5 ? "aiueo" : "auo").indexOf(card.r.slice(-1));
  return i < 0 ? 0 : i;
}

function renderGrid(){
  const title = getDeckTitle();
  gridModalTitle.textContent = t("grid.title",{deck:title});
  const knownInDeck = deck.filter(c => known.has(c.c)).length;
  const kPct = Math.round((knownInDeck / deck.length) * 100);
  gridStatsLabel.textContent = t("grid.stats",{n:knownInDeck,total:deck.length,p:kPct});

  gridMatrix.innerHTML = "";
  const showRomaji = appMode === "learn";
  const chart = (script === "hiragana" || script === "katakana") && gridFilterMode === "all";
  gridMatrix.classList.toggle("chart", chart);

  if (!chart) {
    gridMatrix.style.gridTemplateColumns = "repeat(5, 1fr)";
    let renderedTiles = 0;
    deck.forEach((card, index) => {
      const isKnown = known.has(card.c);
      if (gridFilterMode === "known" && !isKnown) return;
      if (gridFilterMode === "unmastered" && isKnown) return;
      renderedTiles++;
      gridMatrix.appendChild(makeGridTile(card, index, showRomaji));
    });
    if (renderedTiles === 0) {
      gridMatrix.style.gridTemplateColumns = "1fr";
      gridMatrix.innerHTML = `<div style="text-align:center; padding: 24px 12px; color: #94a3b8; font-size: 0.85rem; font-weight: 500;">${t("grid.empty")}</div>`;
    }
    return;
  }

  // Real gojūon chart: basic kana by consonant row, then voiced/semi-voiced, then combos.
  gridMatrix.style.gridTemplateColumns = "1fr";
  const pos = new Map(deck.map((c, i) => [c.c, i]));
  const cards = scriptCards(script);
  const sections = [
    ["grid.basic",  cards.filter(c => !c.v && !c.y), 5],
    ["grid.voiced", cards.filter(c => c.v), 5],
    ["grid.combo",  cards.filter(c => c.y), 3]
  ];
  sections.forEach(([key, list, cols]) => {
    const head = document.createElement("div");
    head.className = "grid-sec-title"; head.textContent = t(key);
    gridMatrix.appendChild(head);
    const body = document.createElement("div");
    body.className = "grid-sec-body";
    body.style.gridTemplateColumns = `repeat(${cols}, 1fr)`;
    const rows = [];
    list.forEach(c => {
      let r = rows.find(x => x.g === c.g);
      if (!r) { r = { g: c.g, cells: Array(cols).fill(null) }; rows.push(r); }
      r.cells[kanaColumn(c, cols)] = c;
    });
    rows.forEach(r => r.cells.forEach(c => {
      if (c && pos.has(c.c)) body.appendChild(makeGridTile(c, pos.get(c.c), showRomaji));
      else { const ghost = document.createElement("div"); ghost.className = "grid-tile ghost"; ghost.setAttribute("aria-hidden", "true"); body.appendChild(ghost); }
    }));
    gridMatrix.appendChild(body);
  });
}
function getDeckTitle(){
  if(script==="both") return t("deck.both.title");
  return t("deck."+script);
}
function updateResetModalText(){
  const title = getDeckTitle();
  if(resetModalTitle) resetModalTitle.textContent = t("reset.title",{deck:title});
  if(resetModalDesc) resetModalDesc.textContent = t("reset.desc",{deck:title});
}
function shuffleArr(arr) {
  const a=[...arr];
  for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]];}
  return a;
}
function buildDeck(s,sh){
  let base=scriptCards(s);
  if(mistakesOnly){ const m=base.filter(c=>isMissed(c.c)); if(m.length) base=m; else mistakesOnly=false; }
  else if(dueOnly){ const due=base.filter(c=>isDue(c.c)); if(due.length) base=due; else dueOnly=false; }
  return sh?shuffleArr(base):base;
}
function scriptLabel(ch){
  if(script!=="both") return t("deck."+script);
  return H.some(x=>x.c===ch)?t("deck.hiragana"):t("deck.katakana");
}

// ─── Firestore sync ──────────────────────────────────────────────
function userDocRef(uid){ return fb.doc(fb.db,"users",uid,"progress","known"); }

// What the server last told us; used to send only the entries that differ.
let lastRemote = { km: {}, srs: {} };

function subscribeKnown(uid){
  if(unsubSnapshot) unsubSnapshot();
  unsubSnapshot = fb.onSnapshot(userDocRef(uid), snap => {
    const data = snap.exists() ? snap.data() : null;
    const remoteKm = kmFromDoc(data), remoteSrs = (data && data.srs) || {};
    lastRemote = { km: remoteKm, srs: remoteSrs };
    kmeta = mergeKm(kmeta, remoteKm);
    known = knownFromMeta(kmeta);
    srs = mergeSrs(srs, remoteSrs);
    saveLocalKnown(); saveLocalSrs();
    render();
    pushLocalChanges();
  }, err => console.warn("Snapshot error",err));
}

async function pushLocalChanges(){
  if(!currentUser || !fb) return false;
  const km = changedEntries(kmeta, lastRemote.km), s = changedEntries(srs, lastRemote.srs);
  if(!Object.keys(km).length && !Object.keys(s).length) return true;
  try {
    await fb.setDoc(userDocRef(currentUser.uid), { km, srs: s, cards: [...known], updatedAt: Date.now() }, { merge: true });
    return true;
  } catch(e){ console.warn("Save error",e); return false; }
}

function saveKnown(){
  saveLocalKnown(); saveLocalSrs();
  return pushLocalChanges();
}

// Signing out on a shared device must not leave the previous person's progress behind. Progress lives in
// their account, so it is pushed first and only cleared from this device once the cloud has it.
async function signOutAndClear(){
  if(!confirm(t("acct.signoutConfirm"))) return;
  const saved = await Promise.race([pushLocalChanges(), new Promise(res => setTimeout(() => res(false), 8000))]);
  if(!saved){ showToast(t("acct.signoutFail"), "⚠️"); return; }
  await fb.signOut(fb.auth);
  [LOCAL_STORAGE_KEY, KMETA_KEY, SRS_KEY, MISS_KEY, DAILY_KEY, DAYS_KEY].forEach(k => { try { localStorage.removeItem(k); } catch(e){} });
  kmeta = {}; known = new Set(); srs = {}; miss = {}; daily = freshDaily(); studyDays = []; lastRemote = { km: {}, srs: {} };
  revisionStreak = 0; currentQuiz = null; flipped = false; masteredDecks.clear();
  render();
  showToast(t("acct.signedOut"), "");
}

// ─── Auth UI ─────────────────────────────────────────────────────
// Single account button, top-right: avatar (or initials) with a small
// sync-status dot. Signed in -> click opens a small dropdown with the
// email and a Sign out button. Signed out -> click opens the sign-in prompt.
const ICON_PERSON = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/></svg>';

function renderAuthBar(){
  authBar.innerHTML = "";
  const wrap = document.createElement("div");
  wrap.className = "account-wrap";

  const btn = document.createElement("button");
  btn.className = "account-btn"; btn.type = "button";

  if(currentUser){
    btn.setAttribute("aria-label",t("acct.menu"));
    if(currentUser.photoURL){
      const img = document.createElement("img");
      img.referrerPolicy = "no-referrer"; img.src = currentUser.photoURL; img.alt = "";
      btn.appendChild(img);
    } else {
      const initials = document.createElement("span");
      initials.className = "initials";
      const src = currentUser.displayName || currentUser.email || "?";
      initials.textContent = src.trim().charAt(0).toUpperCase();
      btn.appendChild(initials);
    }
    const menu = document.createElement("div");
    menu.className = "account-menu";
    const email = document.createElement("div");
    email.className = "menu-email";
    email.textContent = currentUser.email || currentUser.displayName || "";
    const signOutBtn = document.createElement("button");
    signOutBtn.className = "menu-signout-btn";
    signOutBtn.textContent = t("acct.signout");
    signOutBtn.addEventListener("click", signOutAndClear);
    menu.appendChild(email);
    menu.appendChild(signOutBtn);

    btn.addEventListener("click", e=>{ e.stopPropagation(); menu.classList.toggle("open"); });

    // The sync dot sits OUTSIDE .account-btn (as a sibling in the wrapper),
    // not inside it -- .account-btn has overflow:hidden to clip the avatar
    // photo into a circle, which was also clipping the dot since it's
    // positioned to poke past the button's own edge.
    const dot = document.createElement("span");
    dot.className = "sync-dot";
    dot.title = t("acct.on",{who:currentUser.email || "Signed in"});

    wrap.appendChild(btn);
    wrap.appendChild(dot);
    wrap.appendChild(menu);
  } else {
    btn.setAttribute("aria-label",t("acct.signin"));
    btn.innerHTML = ICON_PERSON;
    const dot = document.createElement("span");
    dot.className = "sync-dot offline";
    dot.title = t("acct.off");
    wrap.appendChild(btn);
    wrap.appendChild(dot);
    btn.addEventListener("click", ()=>{ loginPrompt.classList.add("visible"); });
  }

  authBar.appendChild(wrap);
}
document.addEventListener("click", e=>{
  const menu = document.querySelector(".account-menu.open");
  if(menu && !menu.contains(e.target) && !e.target.closest(".account-btn")) menu.classList.remove("open");
});

// ─── Auth state ──────────────────────────────────────────────────
function startAuth(){
  fb.onAuthStateChanged(fb.auth, user => {
    currentUser = user;
    syncEnabled = !!user || lsGet("kana-skip-sync") === "true";
    renderAuthBar();
    if(user){
      loginPrompt.classList.remove("visible");
      subscribeKnown(user.uid);
    } else if(unsubSnapshot){
      unsubSnapshot(); unsubSnapshot = null;
    }
    markBtn.disabled = false;
  });
  // Complete a pending redirect-based sign-in, if one is in progress
  // (the user gets sent back here after signing in on Google's page).
  fb.getRedirectResult(fb.auth).catch(e => console.warn("Redirect sign-in error",e));
}

async function startFirebase(){
  try {
    await loadFirebase();
    startAuth();
  } catch(e){
    console.warn("Firebase failed to load; running without sync", e);
    renderAuthBar();
  }
}

googleLoginBtn.addEventListener("click", async ()=>{
  if(!fb){ showToast(t("toast.syncDown"), "⚠️"); return; }
  const provider = new fb.GoogleAuthProvider();
  try {
    await fb.signInWithPopup(fb.auth, provider);
  } catch(e){
    // Popups are unreliable on many mobile browsers (blocked outright, or
    // storage partitioned between the popup and the opener so the signed-in
    // session never actually persists) -- redirect is the reliable fallback.
    console.warn("Popup sign-in failed, falling back to redirect:",e);
    try { await fb.signInWithRedirect(fb.auth, provider); }
    catch(e2){ console.error("Redirect sign-in also failed:",e2); }
  }
});
lpSkipBtn.addEventListener("click",()=>{ loginPrompt.classList.remove("visible"); syncEnabled = true; lsSet("kana-skip-sync","true"); });

// ─── Render ──────────────────────────────────────────────────────
const streakBadge = document.getElementById("streak-badge");
const masteryBadge = document.getElementById("mastery-badge");
const dueChip = document.getElementById("due-chip");
dueChip.addEventListener("click", () => {
  dueOnly = !dueOnly; if(dueOnly) mistakesOnly = false;
  deck = buildDeck(script, shuffled);
  idx = 0; flipped = false; currentQuiz = null; render();
  showToast(dueOnly ? t("toast.dueOn") : t("toast.dueOff"));
});

const SVG_ATTR = 'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"';
const ICON_CLOCK = `<svg ${SVG_ATTR}><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>`;
const ICON_FLAME = `<svg ${SVG_ATTR}><path d="M12 3c1 3 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 .3 1.4 1 2 2 2 0-3-1-5 1-8z"/></svg>`;
const ICON_OK = `<svg class="quiz-state-icon" ${SVG_ATTR}><path d="m5 12 5 5 9-10"/></svg>`;
const ICON_NO = `<svg class="quiz-state-icon" ${SVG_ATTR}><path d="M6 6l12 12M18 6 6 18"/></svg>`;

// ─── Daily goal, mistakes, progress & settings ───────────────────
const progressBtn = document.getElementById("progress-btn");
const goalRing = document.getElementById("goal-ring");
const goalText = document.getElementById("goal-text");
const missChip = document.getElementById("miss-chip");
const statsPrompt = document.getElementById("stats-prompt");
const statsBody = document.getElementById("stats-body");
const goalPrompt = document.getElementById("goal-prompt");
const goalDesc = document.getElementById("goal-desc");

function rollDaily(){
  if (daily.d !== todayStr()) { daily = freshDaily(); writeJSON(DAILY_KEY, daily); }
}
// A card counts towards today's goal the first time you flip it in Learn, answer it in Revision, or mark it.
function noteStudy(ch, correct){
  rollDaily();
  let changed = false;
  if (!daily.cards.includes(ch)) { daily.cards.push(ch); changed = true; }
  if (correct !== undefined) { daily.a++; if (correct) daily.r++; changed = true; }
  if (!changed) return;
  writeJSON(DAILY_KEY, daily);
  updateGoalUI();
  if (!daily.hit && daily.cards.length >= settings.goal) {
    daily.hit = true;
    const today = todayStr();
    if (!studyDays.includes(today)) studyDays.push(today);
    studyDays = studyDays.slice(-400);
    writeJSON(DAILY_KEY, daily); writeJSON(DAYS_KEY, studyDays);
    showGoalDone();
  }
}
function dailyAccuracy(){ return daily.a ? Math.round(daily.r / daily.a * 100) : null; }
function updateGoalUI(){
  rollDaily();
  const n = daily.cards.length, g = settings.goal;
  const p = Math.min(100, Math.round(n / g * 100));
  if (goalRing) goalRing.style.setProperty("--p", p);
  if (goalText) goalText.textContent = `${Math.min(n, g)}/${g}`;
  if (progressBtn) progressBtn.classList.toggle("done", n >= g);
}
function showGoalDone(){
  playFX("correct"); triggerConfetti(); vibrate([20, 30, 20]);
  setTimeout(() => {
    const acc = dailyAccuracy();
    goalDesc.textContent = [t("done.desc", { n: daily.cards.length }), acc == null ? "" : t("stats.acc", { p: acc }), t("stats.days", { n: dayStreak() })].filter(Boolean).join(" · ");
    goalPrompt.classList.add("visible");
  }, 700);
}

function renderMissChip(){
  if (!missChip) return;
  const n = missCountFor(script);
  if (appMode === "revision" && (n > 0 || mistakesOnly)) {
    missChip.style.display = "inline-flex";
    missChip.innerHTML = `${ICON_NO}<span>${mistakesOnly ? t("miss.only", { n: deck.length }) : t("miss.chip", { n })}</span>`;
    missChip.classList.toggle("on", mistakesOnly);
  } else {
    missChip.style.display = "none";
  }
}
if (missChip) missChip.addEventListener("click", () => {
  mistakesOnly = !mistakesOnly; if (mistakesOnly) dueOnly = false;
  deck = buildDeck(script, shuffled);
  idx = 0; flipped = false; currentQuiz = null; render();
  showToast(mistakesOnly ? t("toast.missOn") : t("toast.missOff"));
});

function startMistakeReview(){
  statsPrompt.classList.remove("visible");
  if (appMode !== "revision") modeRevisionBtn.click();
  const target = missCountFor(script) > 0 ? script : (DECK_ROWS.find(r => r[0] !== "both" && missCountFor(r[0]) > 0) || [script])[0];
  if (target !== script) { const b = document.querySelector(`.tab-btn[data-script="${target}"]`); if (b) b.click(); }
  mistakesOnly = true; dueOnly = false;
  deck = buildDeck(script, shuffled);
  idx = 0; flipped = false; currentQuiz = null; render();
  showToast(t("toast.missOn"));
}

function segRow(name, label, opts){
  return `<div class="set-row"><div class="set-label">${label}</div><div class="seg" data-set="${name}" role="group" aria-label="${label}">` +
    opts.map(([v, l]) => `<button type="button" class="seg-btn${String(settings[name]) === String(v) ? " active" : ""}" data-val="${v}" aria-pressed="${String(settings[name]) === String(v)}">${l}</button>`).join("") +
    `</div></div>`;
}
function renderStats(){
  rollDaily();
  const n = daily.cards.length, g = settings.goal;
  const p = Math.min(100, Math.round(n / g * 100));
  const acc = dailyAccuracy();
  const everything = [...H, ...K, ...N, ...KJ];
  const top = Object.entries(miss).filter(([, e]) => e && e.n > 0)
    .sort((a, b) => b[1].n - a[1].n || (b[1].t || 0) - (a[1].t || 0)).slice(0, 5);
  const openN = Object.keys(miss).filter(isMissed).length;
  const rows = top.map(([ch, e]) => {
    const card = everything.find(c => c.c === ch);
    return `<li><span class="cf-glyph">${esc(ch)}</span><span class="cf-read">${card ? esc(displayAnswer(card)) : ""}</span><span class="cf-n">${t("stats.miss", { n: e.n })}</span></li>`;
  }).join("");
  statsBody.innerHTML = `
    <div class="stats-hero">
      <div class="ring" style="--p:${p}"><span>${p}%</span></div>
      <div class="stats-hero-text">
        <div class="stats-big">${t("stats.cards", { n: Math.min(n, g), goal: g })}</div>
        <div class="stats-sub">${acc == null ? t("stats.accNone") : t("stats.acc", { p: acc })}</div>
        <div class="stats-sub stats-flame">${ICON_FLAME}<span>${t("stats.days", { n: dayStreak() })}</span></div>
      </div>
    </div>
    <h3 class="stats-h">${t("stats.confused")}</h3>
    ${rows ? `<ol class="confused">${rows}</ol>` : `<p class="stats-empty">${t("stats.none")}</p>`}
    <button type="button" class="modal-btn modal-btn-danger stats-review" id="stats-review-btn"${openN ? "" : " disabled"}>${t("stats.review", { n: openN })}</button>
    <h3 class="stats-h">${t("stats.settings")}</h3>
    ${segRow("goal", t("set.goal"), [[10, "10"], [20, "20"], [50, "50"]])}
    ${segRow("qtype", t("set.qtype"), [["choice", t("qt.choice")], ["typing", t("qt.typing")], ["mixed", t("qt.mixed")]])}
    ${segRow("pace", t("set.pace"), [["intense", t("pace.intense")], ["standard", t("pace.standard")], ["relaxed", t("pace.relaxed")]])}`;
}
function openStats(){ renderStats(); statsPrompt.classList.add("visible"); }
if (progressBtn) progressBtn.addEventListener("click", openStats);
if (statsPrompt) {
  statsPrompt.addEventListener("click", e => { if (e.target === statsPrompt) statsPrompt.classList.remove("visible"); });
  document.getElementById("stats-close-btn").addEventListener("click", () => statsPrompt.classList.remove("visible"));
  statsBody.addEventListener("click", e => {
    if (e.target.closest("#stats-review-btn")) { startMistakeReview(); return; }
    const b = e.target.closest(".seg-btn"); if (!b) return;
    const name = b.parentElement.dataset.set, raw = b.dataset.val;
    settings[name] = name === "goal" ? Number(raw) : raw;
    saveSettings();
    if (currentQuiz && !currentQuiz.answered && !currentQuiz.wrong.length) currentQuiz = null;
    renderStats(); render();
  });
}
const goalMoreBtn = document.getElementById("goal-more-btn"), goalStatsBtn = document.getElementById("goal-stats-btn");
if (goalPrompt) {
  goalPrompt.addEventListener("click", e => { if (e.target === goalPrompt) goalPrompt.classList.remove("visible"); });
  goalMoreBtn.addEventListener("click", () => goalPrompt.classList.remove("visible"));
  goalStatsBtn.addEventListener("click", () => { goalPrompt.classList.remove("visible"); openStats(); });
}

// ─── Writing practice (stroke order + trace pad) ─────────────────
// Stroke paths come from KanjiVG (CC BY-SA 3.0), see strokes.json / scripts/build_strokes.py.
const writePrompt = document.getElementById("write-prompt");
const writeBtn = document.getElementById("write-btn");
const writeSvg = document.getElementById("write-svg");
const writeStage = document.getElementById("write-stage");
const writeCanvas = document.getElementById("write-canvas");
const writeHint = document.getElementById("write-hint");
const writeTitle = document.getElementById("write-title");
let strokeData = null, strokePromise = null, writeChar = "";
function loadStrokes(){
  if (strokeData) return Promise.resolve(strokeData);
  if (!strokePromise) {
    strokePromise = fetch("strokes.json").then(r => { if (!r.ok) throw new Error("strokes " + r.status); return r.json(); })
      .then(d => (strokeData = d)).catch(e => { strokePromise = null; throw e; });
  }
  return strokePromise;
}
function strokeStart(d){
  const m = /M\s*(-?[\d.]+)[ ,]\s*(-?[\d.]+)/i.exec(d);
  return m ? [Number(m[1]), Number(m[2])] : [0, 0];
}
function buildWriteSvg(ch){
  const chars = [...ch];
  const missing = chars.some(c => !strokeData[c]);
  writeStage.style.setProperty("--wn", chars.length);
  writeSvg.setAttribute("viewBox", `0 0 ${chars.length * 109} 109`);
  if (missing) { writeSvg.innerHTML = ""; writeHint.textContent = t("write.missing"); return; }
  let ghost = "", anim = "", n = 0;
  chars.forEach((c, ci) => {
    const g = strokeData[c].map(d => `<path d="${d}"/>`).join("");
    ghost += `<g class="w-ghost" transform="translate(${ci * 109},0)">${g}</g>`;
    anim += `<g transform="translate(${ci * 109},0)">` + strokeData[c].map(d => {
      const [x, y] = strokeStart(d); n++;
      return `<path class="w-draw" pathLength="1" d="${d}" style="--i:${n - 1}"/><g class="w-num" style="--i:${n - 1}"><circle cx="${x}" cy="${y}" r="6.5"/><text x="${x}" y="${y + 3.4}" text-anchor="middle">${n}</text></g>`;
    }).join("") + `</g>`;
  });
  writeSvg.dataset.anim = anim;
  writeSvg.innerHTML = ghost + '<g id="w-live"></g>';
  writeHint.textContent = t("write.hint");
}
function playStrokes(){
  const live = writeSvg.querySelector("#w-live");
  if (!live || !writeSvg.dataset.anim) return;
  live.innerHTML = "";
  void writeSvg.getBoundingClientRect(); // restart the CSS animations
  live.innerHTML = writeSvg.dataset.anim;
}
function sizeWriteCanvas(){
  const w = writeCanvas.offsetWidth, h = writeCanvas.offsetHeight;
  if (!w || !h) return;
  const dpr = window.devicePixelRatio || 1;
  writeCanvas.width = Math.round(w * dpr); writeCanvas.height = Math.round(h * dpr);
  const ctx = writeCanvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.lineWidth = Math.max(6, w / 28);
  ctx.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue("--indigo").trim() || "#2C3E7B";
}
function clearWrite(){
  const ctx = writeCanvas.getContext("2d");
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, writeCanvas.width, writeCanvas.height); ctx.restore();
}
function openWrite(){
  if (!writePrompt || !deck[idx]) return;
  writeChar = deck[idx].c;
  writeTitle.textContent = t("write.title", { c: writeChar });
  writeHint.textContent = t("write.loading");
  writeStage.classList.remove("no-guide");
  writePrompt.classList.add("visible");
  loadStrokes().then(() => {
    if (!writePrompt.classList.contains("visible")) return;
    buildWriteSvg(writeChar); sizeWriteCanvas(); clearWrite(); playStrokes();
  }).catch(() => { writeHint.textContent = t("write.missing"); });
}
if (writePrompt) {
  let drawing = false, last = null;
  const pt = e => { const r = writeCanvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  writeCanvas.addEventListener("pointerdown", e => {
    drawing = true; last = pt(e);
    try { writeCanvas.setPointerCapture(e.pointerId); } catch (_) {}
    const ctx = writeCanvas.getContext("2d");
    ctx.beginPath(); ctx.arc(last[0], last[1], ctx.lineWidth / 2, 0, 7); ctx.fillStyle = ctx.strokeStyle; ctx.fill();
    e.preventDefault();
  });
  writeCanvas.addEventListener("pointermove", e => {
    if (!drawing) return;
    const p = pt(e), ctx = writeCanvas.getContext("2d");
    ctx.beginPath(); ctx.moveTo(last[0], last[1]); ctx.lineTo(p[0], p[1]); ctx.stroke();
    last = p; e.preventDefault();
  });
  const stop = () => { drawing = false; };
  writeCanvas.addEventListener("pointerup", stop);
  writeCanvas.addEventListener("pointercancel", stop);
  document.getElementById("write-anim-btn").addEventListener("click", () => { clearWrite(); playStrokes(); });
  document.getElementById("write-guide-btn").addEventListener("click", () => writeStage.classList.toggle("no-guide"));
  document.getElementById("write-clear-btn").addEventListener("click", clearWrite);
  document.getElementById("write-close-btn").addEventListener("click", () => writePrompt.classList.remove("visible"));
  writePrompt.addEventListener("click", e => { if (e.target === writePrompt) writePrompt.classList.remove("visible"); });
  if (writeBtn) writeBtn.addEventListener("click", openWrite);
  window.addEventListener("resize", () => { if (writePrompt.classList.contains("visible")) { sizeWriteCanvas(); } });
}

// ─── Desktop side panels (decks list + today summary); hidden by CSS on small screens ───
const sideDecks = document.getElementById("side-decks");
const sideToday = document.getElementById("side-today");
const DECK_ROWS = [
  ["hiragana","ひ"],["katakana","カ"],["both","両"],["numbers","数"],["kanji","漢"]
];
function renderSidePanels(){
  if(!sideDecks || !sideToday) return;
  const pal = theme==="dark" ? COLORS_DARK : COLORS_LIGHT;
  sideDecks.innerHTML = `<h2 class="panel-title">${t("side.decks")}</h2>` + DECK_ROWS.map(([k,g])=>{
    const name = t("deck."+k);
    const cards = scriptCards(k);
    const n = cards.filter(c=>known.has(c.c)).length;
    const pct = Math.round(n/cards.length*100);
    return `<button type="button" class="deck-row${k===script?" active":""}" data-deck="${k}" style="--c:${pal[k].accent}">
      <span class="deck-glyph">${g}</span>
      <span class="deck-meta"><span class="deck-name">${name}</span><span class="deck-count">${n} / ${cards.length}</span>
      <span class="deck-bar"><span style="width:${pct}%"></span></span></span></button>`;
  }).join("");
  const all = DECK_ROWS.filter(r=>r[0]!=="both").flatMap(r=>scriptCards(r[0]));
  const allKnown = all.filter(c=>known.has(c.c)).length;
  const allPct = Math.round(allKnown/all.length*100);
  const dueTotal = all.filter(c=>isDue(c.c)).length;
  sideToday.innerHTML = `<h2 class="panel-title">${t("side.today")}</h2>
    <div class="today-card"><div class="today-num">${dueTotal}</div><div class="today-label">${t("side.due")}</div>
      <button type="button" class="today-btn" id="side-review-btn"${dueTotal?"":" disabled"}>${t("side.review")}</button></div>
    <div class="today-card today-ring"><div class="ring" style="--p:${allPct}"><span>${allPct}%</span></div>
      <div><div class="today-label">${t("side.overall")}</div><div class="today-sub">${t("side.of",{n:allKnown,total:all.length})}</div></div></div>
    <div class="today-card"><div class="today-num">${Math.min(daily.cards.length, settings.goal)}<span class="today-of"> / ${settings.goal}</span></div><div class="today-label">${t("side.goal")}</div>
      <button type="button" class="today-btn today-btn-quiet" id="side-progress-btn">${t("stats.title")}</button></div>
    <div class="today-duo">
      <div class="today-card"><div class="today-num">${dayStreak()}</div><div class="today-label">${t("side.days")}</div></div>
      <div class="today-card"><div class="today-num">${revisionStreak}</div><div class="today-label">${t("side.streak")}</div></div>
    </div>`;
}
if(sideDecks) sideDecks.addEventListener("click", e=>{
  const row = e.target.closest(".deck-row"); if(!row) return;
  const b = document.querySelector(`.tab-btn[data-script="${row.dataset.deck}"]`); if(b) b.click();
});
if(sideToday) sideToday.addEventListener("click", e=>{
  if(e.target.closest("#side-progress-btn")){ openStats(); return; }
  if(!e.target.closest("#side-review-btn")) return;
  if(appMode!=="revision") modeRevisionBtn.click();
  const target = scriptCards(script).some(c=>isDue(c.c)) ? script : (DECK_ROWS.find(r=>r[0]!=="both" && scriptCards(r[0]).some(c=>isDue(c.c)))||[script])[0];
  if(target!==script){ const b=document.querySelector(`.tab-btn[data-script="${target}"]`); if(b) b.click(); }
  if(!dueOnly) dueChip.click();
});

function render(){
  const card=deck[idx];
  const col=(theme==="dark"?COLORS_DARK:COLORS_LIGHT)[script];
  document.documentElement.style.setProperty("--deck-accent", col.accent);
  document.querySelector('meta[name="theme-color"]').content=col.bg;

  const kanjiEmoji = KANJI_EMOJIS[card.c] ? ` ${KANJI_EMOJIS[card.c]}` : '';
  frontBadge.style.cssText=`background:${col.accent}1f;color:${col.accent}`;
  frontBadge.textContent = card.n ? t("badge.numbers") : `${t("g."+card.g) === "g."+card.g ? card.g : t("g."+card.g)} · ${scriptLabel(card.c)}${kanjiEmoji}`;
  frontChar.textContent=card.c;
  frontChar.classList.toggle("wide",[...card.c].length>1);
  backChar.classList.toggle("wide",[...card.c].length>1);
  frontCheck.style.display=known.has(card.c)?"flex":"none";
  backCheck.style.display=(known.has(card.c)&&!card.n)?"flex":"none";

  backChar.textContent=card.c;
  romajiPill.textContent=`${card.r.toUpperCase()}${kanjiEmoji}`;
  romajiPill.style.background=col.accent;
  romajiPill.classList.toggle("long", romajiPill.textContent.length > 9);

  // Numeral badge (1, 10, 100, ...) sits next to the character on the
  // back only, alongside the romaji answer -- keeps the front a clean
  // guess-the-character prompt. Only the Numbers deck's cards have an
  // 'n' field; hidden otherwise.
  if(card.n){
    backNum.textContent=card.n;
    backNum.style.cssText=`display:inline-flex;background:${col.accent}1f;color:${col.accent}`;
  } else {
    backNum.style.display="none";
  }

  cardInner.style.transform = "";
  cardInner.classList.toggle("flipped",flipped);
  // The hidden face must not be reachable by keyboard or screen reader.
  cardBackFace.inert = !flipped; cardFrontFace.inert = flipped;
  cardBackFace.setAttribute("aria-hidden", flipped ? "false" : "true"); cardFrontFace.setAttribute("aria-hidden", flipped ? "true" : "false");
  prevBtn.style.color=col.accent; nextBtn.style.color=col.accent;
  prevBtn.disabled=idx===0; nextBtn.disabled=idx===deck.length-1;

  markBtn.classList.toggle("known",known.has(card.c));
  markBtn.textContent=known.has(card.c)?t("marked"):t("mark");

  // Known count/percentage are scoped to characters actually in the
  // current deck, so switching tabs doesn't inflate the count with
  // known cards from a different script.
  const knownInDeck = deck.filter(c=>known.has(c.c)).length;
  const pct=Math.round(((idx+1)/deck.length)*100);
  const kPct=Math.round((knownInDeck/deck.length)*100);
  posLbl.textContent=`${idx+1} / ${deck.length}`;
  knownLbl.textContent=t("known.label",{n:knownInDeck,p:kPct});
  posBar.style.width=pct+"%"; knownBar.style.width=kPct+"%";

  // Mastery badge & celebration trigger
  const isMastered = knownInDeck === deck.length && deck.length > 0;
  masteryBadge.style.display = isMastered ? "inline-flex" : "none";
  if (isMastered) {
    if (!masteredDecks.has(script)) {
      masteredDecks.add(script);
      triggerConfetti();
      playFX("correct");
      showToast(t("toast.mastered",{deck:getDeckTitle()}), "🎉");
    }
  } else {
    masteredDecks.delete(script);
  }

  // Due-for-review chip (spaced repetition), Revision mode only
  const dueN = dueCountFor(script);
  if (appMode === "revision" && (dueN > 0 || dueOnly)) {
    dueChip.style.display = "inline-flex";
    dueChip.innerHTML = `${ICON_CLOCK}<span>${dueOnly ? t("dueOnly",{n:deck.length}) : t("due",{n:dueN})}</span>`;
    dueChip.classList.toggle("on", dueOnly);
  } else {
    dueChip.style.display = "none";
  }

  // Streak badge display
  if (appMode === "revision" && revisionStreak > 0) {
    streakBadge.style.display = "inline-flex";
    streakBadge.innerHTML = `${ICON_FLAME}<span>${t("streak",{n:revisionStreak})}</span>`;
  } else {
    streakBadge.style.display = "none";
  }

  tabBtns.forEach(b=>{
    const on=b.dataset.script===script;
    b.classList.toggle("active",on); b.style.color=on?col.accent:"";
    b.setAttribute("aria-pressed", on ? "true" : "false");
  });
  shuffleBtn.classList.toggle("on",shuffled);
  shuffleBtn.style.color=shuffled?col.accent:"";

  updateResetModalText();
  if (flipped && appMode === "learn") noteStudy(card.c);
  renderMissChip();
  updateGoalUI();
  renderQuizUI();
  renderSidePanels();
}

// ─── Desktop 3D Parallax Tilt ────────────────────────────────────
cardScene.addEventListener("mousemove", e => {
  if (window.matchMedia("(hover: hover)").matches && !flipped && !animating) {
    const rect = cardScene.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    cardInner.style.transform = `rotateY(${x * 14}deg) rotateX(${-y * 14}deg)`;
  }
});
cardScene.addEventListener("mouseleave", () => {
  if (!flipped) {
    cardInner.style.transform = "";
  }
});

// ─── Navigate ────────────────────────────────────────────────────
// Every way of changing card (swipe, buttons, arrow keys) uses the same motion: the current card
// leaves in the direction of travel, the next one is rendered off-screen and glides in. Nothing
// fades to blank, so it reads as one card replacing another rather than a reload.
const reduceMotion = () => !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
function cardTransition(ms, ease){ cardScene.style.transition = `transform ${ms}ms ${ease}, opacity ${ms}ms ease`; }
function snapBack(){
  cardTransition(260, "cubic-bezier(.2,.9,.3,1.2)");
  cardScene.style.transform = ""; cardScene.style.opacity = "";
  setTimeout(() => { cardScene.style.transition = ""; }, 280);
}
function goTo(dir, fromX){
  if(animating) return;
  const next = idx + dir;
  if(next < 0 || next >= deck.length){ snapBack(); return; }
  animating = true;
  cardScene.style.animation = "none";   // the entrance animation would otherwise override inline motion
  const go = () => { flipped = false; idx = next; currentQuiz = null; render(); };
  if(reduceMotion()){ go(); setTimeout(() => { animating = false; }, 50); return; }
  const out = dir > 0 ? -1 : 1;
  cardTransition(170, "cubic-bezier(.4,0,1,1)");
  cardScene.style.transform = `translateX(${out * 115}%) rotate(${out * 9}deg)`; cardScene.style.opacity = "0";
  setTimeout(() => {
    cardInner.classList.add("instant");           // new card appears face-up-side without a spin-back
    go();
    cardScene.style.transition = "none";
    cardScene.style.transform = `translateX(${-out * 70}px) scale(.94)`; cardScene.style.opacity = "0";
    void cardScene.offsetWidth;
    cardTransition(300, "cubic-bezier(.2,.8,.2,1)");
    cardScene.style.transform = ""; cardScene.style.opacity = "";
    setTimeout(() => { animating = false; }, 60);
    setTimeout(() => { cardScene.style.transition = ""; cardInner.classList.remove("instant"); }, 330);
  }, 175);
}

function vibrate(pattern){
  try { if(navigator.vibrate) navigator.vibrate(pattern); } catch(e){}
}

// ─── Pronunciation (Web Speech API) ────────────────────────────────
function speak(text){
  if(!("speechSynthesis" in window)) return;
  speechSynthesis.cancel(); // stop any utterance already playing
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "ja-JP"; u.rate = 0.8;
  speechSynthesis.speak(u);
}
function speakerClick(btn){
  return e=>{
    e.stopPropagation();
    speak(deck[idx].c);
    btn.classList.remove("speaking"); void btn.offsetWidth; btn.classList.add("speaking");
  };
}
speakerBack.addEventListener("click", speakerClick(speakerBack));

// ─── Touch swipe ─────────────────────────────────────────────────
// The card tracks the finger (with a slight tilt), then either flies off and the next card glides in,
// or springs back. A short flick commits even if it is not far; the ends of the deck resist.
let tx=0,ty=0,tt=0,touchHandled=false,touchTimer=0,dragging=false,dragDead=false;
// The flag only has to outlive the synthetic click a touch generates (a few hundred ms);
// clearing it afterwards stops a stale flag from swallowing the first real mouse click
// on laptops that have both a touchscreen and a mouse.
function markTouchHandled(){ touchHandled=true; clearTimeout(touchTimer); touchTimer=setTimeout(()=>{touchHandled=false;},700); }
const noSwipeTarget = e => e.target.closest(".speaker-btn") || e.target.closest(".quiz-container");
cardScene.addEventListener("touchstart",e=>{
  if(noSwipeTarget(e)) return;
  tx=e.touches[0].clientX;ty=e.touches[0].clientY;tt=Date.now(); dragging=false; dragDead=false;
},{passive:true});
cardScene.addEventListener("touchmove",e=>{
  if(noSwipeTarget(e) || dragDead || animating) return;
  const dx=e.touches[0].clientX-tx, dy=e.touches[0].clientY-ty;
  if(!dragging){
    if(Math.abs(dy)>10 && Math.abs(dy)>Math.abs(dx)){ dragDead=true; return; }   // vertical scroll: leave it alone
    if(Math.abs(dx)<8 || Math.abs(dx)<Math.abs(dy)*1.2) return;
    dragging=true; cardScene.style.animation="none"; cardScene.style.transition="none";
  }
  e.preventDefault();
  const atEdge = (dx>0 && idx===0) || (dx<0 && idx===deck.length-1);
  const x = atEdge ? dx*0.22 : dx;
  cardScene.style.transform=`translateX(${x}px) rotate(${x/28}deg)`;
  cardScene.style.opacity=String(1-Math.min(Math.abs(x)/520,.3));
},{passive:false});
cardScene.addEventListener("touchcancel",()=>{ if(dragging){ dragging=false; snapBack(); } });
cardScene.addEventListener("touchend",e=>{
  if(noSwipeTarget(e)) return;
  const dx=e.changedTouches[0].clientX-tx, dy=e.changedTouches[0].clientY-ty, dt=Date.now()-tt;
  const wasDragging=dragging; dragging=false;
  if(!wasDragging && dt<300&&Math.abs(dx)<10&&Math.abs(dy)<10){
    markTouchHandled(); e.preventDefault();
    flipped=!flipped; playFX("flip"); render();
    return;
  }
  const horizontal = Math.abs(dx)>Math.abs(dy)*1.5;
  const commit = horizontal && (Math.abs(dx)>70 || (Math.abs(dx)>40 && dt<350));
  if(commit){
    markTouchHandled(); e.preventDefault(); vibrate(8);
    goTo(dx<0?1:-1);
  } else if(wasDragging){
    markTouchHandled(); e.preventDefault();
    snapBack();
  }
},{passive:false});

// ─── Button events ───────────────────────────────────────────────
// Mobile browsers fire a synthetic click after touchend; touchHandled
// (plus the preventDefault above) stops that from double-toggling the flip.
cardScene.addEventListener("click",e=>{
  if(e.target.closest(".speaker-btn") || e.target.closest(".quiz-container")) return;
  if(touchHandled){ touchHandled=false; return; }
  flipped=!flipped; playFX("flip"); render();
});
prevBtn.addEventListener("click",()=>goTo(-1));
nextBtn.addEventListener("click",()=>goTo(1));

function celebrateKnown(){
  markBtn.classList.remove("pop"); frontCheck.classList.remove("pop"); backCheck.classList.remove("pop");
  // force reflow so the animation can re-trigger on rapid toggles
  void markBtn.offsetWidth;
  markBtn.classList.add("pop"); frontCheck.classList.add("pop"); backCheck.classList.add("pop");
  if(known.has(deck[idx].c)){ cardScene.classList.remove("hop"); void cardScene.offsetWidth; cardScene.classList.add("hop"); setTimeout(()=>cardScene.classList.remove("hop"), 480); }
  setTimeout(()=>{ markBtn.classList.remove("pop"); frontCheck.classList.remove("pop"); backCheck.classList.remove("pop"); },600);
}

markBtn.addEventListener("click",()=>{
  const card = deck[idx];
  const nowKnown = !known.has(card.c);
  setKnown(card.c, nowKnown);
  if(nowKnown) noteStudy(card.c);
  render();
  if(nowKnown) {
    celebrateKnown();
    playFX("correct");
    vibrate(15);
  }
  saveKnown();

  if(!currentUser && !syncEnabled){
    loginPrompt.classList.add("visible");
  }
});

shuffleBtn.addEventListener("click",()=>{
  shuffled=!shuffled; deck=buildDeck(script,shuffled);
  idx=0;flipped=false;currentQuiz=null;render();
  showToast(shuffled ? t("toast.shuffled") : t("toast.unshuffled"), shuffled ? "🔀" : "");
});

resetBtn.addEventListener("click",()=>{
  updateResetModalText();
  resetPrompt.classList.add("visible");
});
resetCancelBtn.addEventListener("click",()=>{
  resetPrompt.classList.remove("visible");
});
resetPrompt.addEventListener("click",(e)=>{
  if(e.target === resetPrompt) resetPrompt.classList.remove("visible");
});
resetConfirmBtn.addEventListener("click",()=>{
  resetPrompt.classList.remove("visible");
  idx=0;flipped=false;
  const resetAt = Date.now();
  scriptCards(script).forEach(c => {
    known.delete(c.c);
    kmeta[c.c] = { k: 0, t: resetAt };
    srs[c.c] = { s: -1, d: Number.MAX_SAFE_INTEGER, t: resetAt };
  });
  dueOnly=false; mistakesOnly=false;
  scriptCards(script).forEach(c => { delete miss[c.c]; });
  writeJSON(MISS_KEY, miss);
  currentQuiz=null;revisionStreak=0;masteredDecks.delete(script);
  deck=buildDeck(script,shuffled);
  render();
  showToast(t("toast.resetDone",{deck:getDeckTitle()}), "↺");
  saveKnown();
});

// Grid Modal Listeners
gridBtn.addEventListener("click", () => {
  renderGrid();
  gridPrompt.classList.add("visible");
});
gridCloseBottomBtn.addEventListener("click", () => gridPrompt.classList.remove("visible"));
gridPrompt.addEventListener("click", (e) => {
  if (e.target === gridPrompt) gridPrompt.classList.remove("visible");
});

const gridFilterPills = document.querySelectorAll(".grid-filter-pill");
gridFilterPills.forEach(pill => {
  pill.addEventListener("click", () => {
    gridFilterPills.forEach(p => p.classList.remove("active"));
    pill.classList.add("active");
    gridFilterMode = pill.getAttribute("data-filter");
    renderGrid();
  });
});

window.addEventListener("storage", e => {
  if(e.key === LOCAL_STORAGE_KEY || e.key === KMETA_KEY){
    kmeta = loadLocalKmeta(); known = knownFromMeta(kmeta);
    render();
  } else if(e.key === SRS_KEY){
    srs = loadLocalSrs();
    render();
  } else if(e.key === MISS_KEY){
    const m = readJSON(MISS_KEY, {}); miss = Array.isArray(m) ? {} : m;
    render();
  } else if(e.key === DAILY_KEY){
    daily = loadDaily(); render();
  } else if(e.key === DAYS_KEY){
    const a = readJSON(DAYS_KEY, []); studyDays = Array.isArray(a) ? a : []; render();
  } else if(e.key === SETTINGS_KEY){
    settings = loadSettings(); currentQuiz = null; render();
  }
});
tabBtns.forEach(b=>b.addEventListener("click",()=>{
  script=b.dataset.script; deck=buildDeck(script,shuffled);
  idx=0;flipped=false;currentQuiz=null;render();
}));
document.addEventListener("keydown",e=>{
  if(e.target.tagName==="INPUT" || e.target.tagName==="TEXTAREA") return;
  if(e.ctrlKey || e.metaKey || e.altKey) return;   // leave browser/OS shortcuts (Ctrl+S, Cmd+K, ...) alone
  if(e.key==="Escape"){
    resetPrompt.classList.remove("visible");
    kbdPrompt.classList.remove("visible");
    loginPrompt.classList.remove("visible");
    gridPrompt.classList.remove("visible");
    [statsPrompt, goalPrompt, writePrompt].forEach(m => m && m.classList.remove("visible"));
    return;
  }
  const isModalOpen = document.querySelector(".login-prompt.visible") !== null;
  if (isModalOpen) return;

  if(e.key==="ArrowRight")goTo(1);
  if(e.key==="ArrowLeft")goTo(-1);
  if(e.key===" "||e.key==="ArrowUp"||e.key==="ArrowDown"){
    e.preventDefault();
    flipped=!flipped;
    playFX("flip");
    render();
  }
  if((e.key.toLowerCase()==="k" || e.key.toLowerCase()==="m") && !e.repeat){
    markBtn.click();
  }
  if(e.key.toLowerCase()==="w"){ openWrite(); }
  if(e.key.toLowerCase()==="g"){
    renderGrid();
    gridPrompt.classList.toggle("visible");
  }
  if(e.key.toLowerCase()==="s"){
    if (appMode === "learn" || flipped) {
      speak(deck[idx].c);
    }
  }
  if(e.key==="?"){
    kbdPrompt.classList.toggle("visible");
  }
  if(appMode==="revision" && currentQuiz && currentQuiz.answered && e.key==="Enter"){ goTo(1); return; }
  if(appMode==="revision" && flipped && currentQuiz && !currentQuiz.answered && currentQuiz.type==="choice"){
    if(e.key==="1") selectQuizOption(0);
    if(e.key==="2") selectQuizOption(1);
    if(e.key==="3") selectQuizOption(2);
  }
});

// ─── Language toggle ─────────────────────────────────────────────
function applyLanguage(){
  applyStaticI18n(); applyTheme(); updateSoundUI(); renderAuthBar();
  render();
  if(gridPrompt.classList.contains("visible")) renderGrid();
}
const langToggleBtn = document.getElementById("lang-toggle-btn");
if(langToggleBtn) langToggleBtn.addEventListener("click", ()=>{
  softSwap("lang-anim");
  lang = lang === "ja" ? "en" : "ja";
  try { localStorage.setItem("kana-lang", lang); } catch(e){}
  applyLanguage();
});

// ─── Dialog accessibility: roles, focus into the dialog, Tab kept inside, focus restored on close ───
document.querySelectorAll(".login-prompt").forEach(m => {
  const box = m.querySelector(".login-box"); if (!box) return;
  const h = m.querySelector("h2");
  box.setAttribute("role", "dialog"); box.setAttribute("aria-modal", "true"); box.tabIndex = -1;
  if (h) { if (!h.id) h.id = (m.id || "dlg") + "-title"; box.setAttribute("aria-labelledby", h.id); }
  const focusables = () => [...box.querySelectorAll('button:not([disabled]), a[href], input:not([disabled]), [tabindex="0"]')];
  if (typeof MutationObserver !== "undefined") {
    new MutationObserver(() => {
      if (m.classList.contains("visible")) {
        m._prev = document.activeElement;
        setTimeout(() => { const f = focusables()[0] || box; try { f.focus({ preventScroll: true }); } catch (e) {} }, 60);
      } else if (m._prev) {
        const prev = m._prev; m._prev = null;
        if (prev && prev.isConnected && prev !== document.body) { try { prev.focus({ preventScroll: true }); } catch (e) {} }
      }
    }).observe(m, { attributes: true, attributeFilter: ["class"] });
  }
  m.addEventListener("keydown", e => {
    if (e.key !== "Tab") return;
    const f = focusables(); if (!f.length) { e.preventDefault(); return; }
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && (document.activeElement === first || document.activeElement === box)) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });
});

// ─── Init ────────────────────────────────────────────────────────
applyStaticI18n();
render();
startFirebase();

if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("sw.js", { updateViaCache: "none" }).catch(e => console.warn("Service worker registration failed", e));
  });
}
