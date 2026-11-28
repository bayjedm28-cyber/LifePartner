from flask import Flask, render_template, request, redirect, session, url_for, flash
import sqlite3
import re
import json
import hashlib
import base64
from datetime import date, datetime
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from pathlib import Path
import os

BASE = Path(__file__).resolve().parent
DB = BASE / "database" / "life_partner.db"
UPLOAD_DIR = BASE / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
ALLOWED_EXT = {"png", "jpg", "jpeg", "gif", "webp", "mp4", "webm", "pdf"}

app = Flask(__name__)
app.secret_key = os.environ.get("LIFEPARTNER_SECRET_KEY") or os.urandom(32)


LANGUAGES = {
    "bn": "বাংলা", "en": "English", "hi": "हिन्दी", "ar": "العربية",
    "ja": "日本語", "zh": "中文", "es": "Español", "fr": "Français",
    "de": "Deutsch", "pt": "Português", "ru": "Русский", "it": "Italiano",
    "tr": "Türkçe", "ko": "한국어", "id": "Bahasa Indonesia", "ms": "Bahasa Melayu",
    "th": "ไทย", "vi": "Tiếng Việt", "ur": "اردو", "ne": "नेपाली"
}
# Translation strings used throughout the app. Add new keys here when adding pages.
TEXT = {
"bn": {"welcome":"স্বাগতম","create":"নতুন অ্যাকাউন্ট তৈরি","full_name":"পূর্ণ নাম","mobile":"মোবাইল নম্বর","password":"পাসওয়ার্ড","create_account":"অ্যাকাউন্ট তৈরি করো","login":"লগইন","have_account":"আগে অ্যাকাউন্ট আছে?","no_account":"অ্যাকাউন্ট নেই?","welcome_login":"আবার স্বাগতম","dashboard":"ড্যাশবোর্ড","love_test":"লাভ টেস্ট","student":"স্টুডেন্ট পাসবুক","teacher":"টিচার পাসবুক","business":"ব্যবসার হিসাব","money":"টাকার হিসাব","calculator":"ক্যালকুলেটর","ai":"এআই সহকারী","profile":"আমার প্রোফাইল","logout":"লগআউট","save":"সংরক্ষণ","description":"বিবরণ / নাম","amount":"টাকার পরিমাণ","note":"নোট","history":"আগের হিসাব","language":"ভাষা","theme":"থিম","back":"ড্যাশবোর্ডে ফিরে যাও","password_hint":"কমপক্ষে ৮ অক্ষর: বড় হাতের, ছোট হাতের, সংখ্যা ও চিহ্ন।","send":"পাঠাও","demo_ai":"এটি প্রাথমিক ডেমো সহকারী। আসল AI সংযোগ এখনো যোগ করা হয়নি।","quiz_hint":"প্রতিটি বিষয়ে উত্তর বেছে নাও। এটি শুধু মজার কুইজ।","care":"তোমরা কি একে অপরের খোঁজ রাখো?","trust":"তোমাদের মধ্যে বিশ্বাস আছে?","respect":"একে অপরকে সম্মান করো?","talk":"খোলাখুলি কথা বলো?","result":"ফলাফল দেখো","score":"তোমার কুইজ স্কোর","yes":"হ্যাঁ","sometimes":"কখনো কখনো","no":"না","always":"সবসময়","your_name":"তোমার নাম","enter_mobile":"মোবাইল নম্বর লিখো","enter_password":"পাসওয়ার্ড লিখো","companion":"তোমার জীবনের সঙ্গী"},
"en": {"welcome":"Welcome","create":"Create a new account","full_name":"Full name","mobile":"Mobile number","password":"Password","create_account":"CREATE ACCOUNT","login":"LOGIN","have_account":"Already have an account?","no_account":"Don't have an account?","welcome_login":"Welcome back","dashboard":"Dashboard","love_test":"Love Test","student":"Student Passbook","teacher":"Teacher Passbook","business":"Business Book","money":"Money Manager","calculator":"Calculator","ai":"AI Assistant","profile":"My Profile","logout":"Logout","save":"Save","description":"Description / Name","amount":"Amount","note":"Note","history":"Previous records","language":"Language","theme":"Theme","back":"Back to Dashboard","password_hint":"At least 8 characters with uppercase, lowercase, number and symbol.","send":"Send","demo_ai":"This is a demo assistant. A real AI connection has not been added yet.","quiz_hint":"Choose an answer for each topic. This is only a fun quiz.","care":"Do you care for each other?","trust":"Do you trust each other?","respect":"Do you respect each other?","talk":"Do you communicate openly?","result":"Show result","score":"Your quiz score","yes":"Yes","sometimes":"Sometimes","no":"No","always":"Always","your_name":"Your name","enter_mobile":"Enter mobile number","enter_password":"Enter password","companion":"Your Life Companion"},
"hi": {"welcome":"स्वागत है","create":"नया खाता बनाएं","full_name":"पूरा नाम","mobile":"मोबाइल नंबर","password":"पासवर्ड","create_account":"खाता बनाएं","login":"लॉगिन","have_account":"पहले से खाता है?","no_account":"खाता नहीं है?","welcome_login":"वापसी पर स्वागत है","dashboard":"डैशबोर्ड","love_test":"लव टेस्ट","student":"विद्यार्थी पासबुक","teacher":"शिक्षक पासबुक","business":"व्यापार बही","money":"धन प्रबंधक","calculator":"कैलकुलेटर","ai":"AI सहायक","profile":"मेरी प्रोफ़ाइल","logout":"लॉगआउट","save":"सहेजें","description":"विवरण / नाम","amount":"राशि","note":"नोट","history":"पुराने रिकॉर्ड","language":"भाषा","theme":"थीम","back":"डैशबोर्ड पर वापस","password_hint":"कम से कम 8 अक्षर: बड़े, छोटे, अंक और चिह्न।","send":"भेजें","demo_ai":"यह डेमो सहायक है। वास्तविक AI अभी जोड़ा नहीं गया है।","quiz_hint":"हर विषय के लिए उत्तर चुनें। यह केवल मज़ेदार क्विज़ है।","care":"क्या आप एक-दूसरे की परवाह करते हैं?","trust":"क्या आप एक-दूसरे पर भरोसा करते हैं?","respect":"क्या आप एक-दूसरे का सम्मान करते हैं?","talk":"क्या आप खुलकर बात करते हैं?","result":"परिणाम देखें","score":"आपका क्विज़ स्कोर","yes":"हाँ","sometimes":"कभी-कभी","no":"नहीं","always":"हमेशा","your_name":"आपका नाम","enter_mobile":"मोबाइल नंबर दर्ज करें","enter_password":"पासवर्ड दर्ज करें","companion":"आपका जीवन साथी"},
"ar": {"welcome":"مرحباً","create":"إنشاء حساب جديد","full_name":"الاسم الكامل","mobile":"رقم الهاتف","password":"كلمة المرور","create_account":"إنشاء حساب","login":"تسجيل الدخول","have_account":"لديك حساب بالفعل؟","no_account":"ليس لديك حساب؟","welcome_login":"مرحباً بعودتك","dashboard":"لوحة التحكم","love_test":"اختبار الحب","student":"دفتر الطالب","teacher":"دفتر المعلم","business":"دفتر الأعمال","money":"إدارة الأموال","calculator":"آلة حاسبة","ai":"مساعد ذكي","profile":"ملفي الشخصي","logout":"تسجيل الخروج","save":"حفظ","description":"الوصف / الاسم","amount":"المبلغ","note":"ملاحظة","history":"السجلات السابقة","language":"اللغة","theme":"المظهر","back":"العودة إلى لوحة التحكم","password_hint":"٨ أحرف على الأقل مع أحرف كبيرة وصغيرة ورقم ورمز.","send":"إرسال","demo_ai":"هذا مساعد تجريبي. لم تتم إضافة اتصال AI حقيقي بعد.","quiz_hint":"اختر إجابة لكل موضوع. هذا اختبار ترفيهي فقط.","care":"هل تهتمان ببعضكما؟","trust":"هل تثقان ببعضكما؟","respect":"هل تحترمان بعضكما؟","talk":"هل تتحدثان بصراحة؟","result":"اعرض النتيجة","score":"نتيجة الاختبار","yes":"نعم","sometimes":"أحياناً","no":"لا","always":"دائماً","your_name":"اسمك","enter_mobile":"أدخل رقم الهاتف","enter_password":"أدخل كلمة المرور","companion":"رفيق حياتك"},
"ja": {"welcome":"ようこそ","create":"新しいアカウントを作成","full_name":"氏名","mobile":"携帯電話番号","password":"パスワード","create_account":"アカウント作成","login":"ログイン","have_account":"アカウントをお持ちですか？","no_account":"アカウントをお持ちでないですか？","welcome_login":"おかえりなさい","dashboard":"ダッシュボード","love_test":"ラブテスト","student":"学生パスブック","teacher":"教師パスブック","business":"ビジネス帳簿","money":"家計管理","calculator":"電卓","ai":"AIアシスタント","profile":"プロフィール","logout":"ログアウト","save":"保存","description":"説明 / 名前","amount":"金額","note":"メモ","history":"過去の記録","language":"言語","theme":"テーマ","back":"ダッシュボードに戻る","password_hint":"大文字、小文字、数字、記号を含む8文字以上。","send":"送信","demo_ai":"これはデモアシスタントです。AI接続はまだ追加されていません。","quiz_hint":"各項目の答えを選んでください。楽しいクイズです。","care":"お互いを気にかけていますか？","trust":"お互いを信頼していますか？","respect":"お互いを尊重していますか？","talk":"率直に話していますか？","result":"結果を見る","score":"クイズのスコア","yes":"はい","sometimes":"時々","no":"いいえ","always":"いつも","your_name":"あなたの名前","enter_mobile":"電話番号を入力","enter_password":"パスワードを入力","companion":"あなたの人生のパートナー"},
"zh": {"welcome":"欢迎","create":"创建新账户","full_name":"姓名","mobile":"手机号码","password":"密码","create_account":"创建账户","login":"登录","have_account":"已有账户？","no_account":"还没有账户？","welcome_login":"欢迎回来","dashboard":"控制面板","love_test":"爱情测试","student":"学生账本","teacher":"教师账本","business":"商业账本","money":"财务管理","calculator":"计算器","ai":"AI助手","profile":"我的资料","logout":"退出登录","save":"保存","description":"说明 / 名称","amount":"金额","note":"备注","history":"历史记录","language":"语言","theme":"主题","back":"返回控制面板","password_hint":"至少8位，包含大小写字母、数字和符号。","send":"发送","demo_ai":"这是演示助手，尚未连接真实AI。","quiz_hint":"为每个项目选择答案。这只是趣味测验。","care":"你们互相关心吗？","trust":"你们互相信任吗？","respect":"你们互相尊重吗？","talk":"你们坦诚交流吗？","result":"查看结果","score":"测验分数","yes":"是","sometimes":"有时","no":"否","always":"总是","your_name":"你的名字","enter_mobile":"输入手机号码","enter_password":"输入密码","companion":"你的人生伴侣"},
"es": {"welcome":"Bienvenido","create":"Crear una cuenta nueva","full_name":"Nombre completo","mobile":"Número de móvil","password":"Contraseña","create_account":"CREAR CUENTA","login":"INICIAR SESIÓN","have_account":"¿Ya tienes una cuenta?","no_account":"¿No tienes cuenta?","welcome_login":"Bienvenido de nuevo","dashboard":"Panel","love_test":"Test de amor","student":"Libreta del estudiante","teacher":"Libreta del profesor","business":"Libro de negocio","money":"Gestor de dinero","calculator":"Calculadora","ai":"Asistente IA","profile":"Mi perfil","logout":"Cerrar sesión","save":"Guardar","description":"Descripción / Nombre","amount":"Cantidad","note":"Nota","history":"Registros anteriores","language":"Idioma","theme":"Tema","back":"Volver al panel","password_hint":"Mínimo 8 caracteres con mayúscula, minúscula, número y símbolo.","send":"Enviar","demo_ai":"Este es un asistente de demostración. Aún no hay conexión de IA real.","quiz_hint":"Elige una respuesta para cada tema. Es solo un cuestionario divertido.","care":"¿Se cuidan mutuamente?","trust":"¿Confían el uno en el otro?","respect":"¿Se respetan?","talk":"¿Hablan abiertamente?","result":"Ver resultado","score":"Tu puntuación","yes":"Sí","sometimes":"A veces","no":"No","always":"Siempre","your_name":"Tu nombre","enter_mobile":"Introduce el móvil","enter_password":"Introduce la contraseña","companion":"Tu compañero de vida"},
"fr": {"welcome":"Bienvenue","create":"Créer un nouveau compte","full_name":"Nom complet","mobile":"Numéro de mobile","password":"Mot de passe","create_account":"CRÉER UN COMPTE","login":"CONNEXION","have_account":"Vous avez déjà un compte ?","no_account":"Pas encore de compte ?","welcome_login":"Bon retour","dashboard":"Tableau de bord","love_test":"Test d’amour","student":"Carnet étudiant","teacher":"Carnet enseignant","business":"Livre de comptes","money":"Gestion d’argent","calculator":"Calculatrice","ai":"Assistant IA","profile":"Mon profil","logout":"Déconnexion","save":"Enregistrer","description":"Description / Nom","amount":"Montant","note":"Note","history":"Historique","language":"Langue","theme":"Thème","back":"Retour au tableau de bord","password_hint":"8 caractères minimum avec majuscule, minuscule, chiffre et symbole.","send":"Envoyer","demo_ai":"Ceci est un assistant de démonstration. L’IA réelle n’est pas encore connectée.","quiz_hint":"Choisissez une réponse pour chaque sujet. Quiz ludique uniquement.","care":"Prenez-vous soin l’un de l’autre ?","trust":"Vous faites-vous confiance ?","respect":"Vous respectez-vous ?","talk":"Parlez-vous ouvertement ?","result":"Voir le résultat","score":"Votre score","yes":"Oui","sometimes":"Parfois","no":"Non","always":"Toujours","your_name":"Votre nom","enter_mobile":"Saisir le numéro mobile","enter_password":"Saisir le mot de passe","companion":"Votre compagnon de vie"},
"de": {"welcome":"Willkommen","create":"Neues Konto erstellen","full_name":"Vollständiger Name","mobile":"Handynummer","password":"Passwort","create_account":"KONTO ERSTELLEN","login":"ANMELDEN","have_account":"Hast du bereits ein Konto?","no_account":"Noch kein Konto?","welcome_login":"Willkommen zurück","dashboard":"Dashboard","love_test":"Liebestest","student":"Schülerkonto","teacher":"Lehrerkonto","business":"Geschäftsbuch","money":"Geldverwaltung","calculator":"Taschenrechner","ai":"KI-Assistent","profile":"Mein Profil","logout":"Abmelden","save":"Speichern","description":"Beschreibung / Name","amount":"Betrag","note":"Notiz","history":"Frühere Einträge","language":"Sprache","theme":"Design","back":"Zurück zum Dashboard","password_hint":"Mindestens 8 Zeichen mit Groß-/Kleinbuchstaben, Zahl und Symbol.","send":"Senden","demo_ai":"Dies ist ein Demo-Assistent. Eine echte KI-Verbindung fehlt noch.","quiz_hint":"Wähle für jedes Thema eine Antwort. Nur ein Spaß-Quiz.","care":"Kümmert ihr euch umeinander?","trust":"Vertraut ihr einander?","respect":"Respektiert ihr euch?","talk":"Redet ihr offen miteinander?","result":"Ergebnis anzeigen","score":"Dein Quiz-Ergebnis","yes":"Ja","sometimes":"Manchmal","no":"Nein","always":"Immer","your_name":"Dein Name","enter_mobile":"Handynummer eingeben","enter_password":"Passwort eingeben","companion":"Dein Lebensbegleiter"},
"pt": {"welcome":"Bem-vindo","create":"Criar nova conta","full_name":"Nome completo","mobile":"Número de celular","password":"Senha","create_account":"CRIAR CONTA","login":"ENTRAR","have_account":"Já tem uma conta?","no_account":"Não tem conta?","welcome_login":"Bem-vindo de volta","dashboard":"Painel","love_test":"Teste do amor","student":"Caderneta do aluno","teacher":"Caderneta do professor","business":"Livro comercial","money":"Gestor financeiro","calculator":"Calculadora","ai":"Assistente IA","profile":"Meu perfil","logout":"Sair","save":"Salvar","description":"Descrição / Nome","amount":"Valor","note":"Nota","history":"Registros anteriores","language":"Idioma","theme":"Tema","back":"Voltar ao painel","password_hint":"Mínimo 8 caracteres com maiúscula, minúscula, número e símbolo.","send":"Enviar","demo_ai":"Este é um assistente de demonstração. A conexão real de IA ainda não foi adicionada.","quiz_hint":"Escolha uma resposta para cada tópico. É apenas um quiz divertido.","care":"Vocês cuidam um do outro?","trust":"Vocês confiam um no outro?","respect":"Vocês se respeitam?","talk":"Vocês conversam abertamente?","result":"Ver resultado","score":"Sua pontuação","yes":"Sim","sometimes":"Às vezes","no":"Não","always":"Sempre","your_name":"Seu nome","enter_mobile":"Digite o celular","enter_password":"Digite a senha","companion":"Seu companheiro de vida"},
"ru": {"welcome":"Добро пожаловать","create":"Создать аккаунт","full_name":"Полное имя","mobile":"Номер телефона","password":"Пароль","create_account":"СОЗДАТЬ АККАУНТ","login":"ВОЙТИ","have_account":"Уже есть аккаунт?","no_account":"Нет аккаунта?","welcome_login":"С возвращением","dashboard":"Панель","love_test":"Тест любви","student":"Учет студента","teacher":"Учет учителя","business":"Бизнес-книга","money":"Учет денег","calculator":"Калькулятор","ai":"ИИ-помощник","profile":"Мой профиль","logout":"Выйти","save":"Сохранить","description":"Описание / Имя","amount":"Сумма","note":"Заметка","history":"Предыдущие записи","language":"Язык","theme":"Тема","back":"Назад к панели","password_hint":"Не менее 8 символов: верхний и нижний регистр, цифра и знак.","send":"Отправить","demo_ai":"Это демонстрационный помощник. Реальное подключение ИИ пока не добавлено.","quiz_hint":"Выберите ответ для каждой темы. Это развлекательная викторина.","care":"Вы заботитесь друг о друге?","trust":"Вы доверяете друг другу?","respect":"Вы уважаете друг друга?","talk":"Вы открыто общаетесь?","result":"Показать результат","score":"Ваш результат","yes":"Да","sometimes":"Иногда","no":"Нет","always":"Всегда","your_name":"Ваше имя","enter_mobile":"Введите номер телефона","enter_password":"Введите пароль","companion":"Ваш спутник жизни"},
"it": {"welcome":"Benvenuto","create":"Crea un nuovo account","full_name":"Nome completo","mobile":"Numero di cellulare","password":"Password","create_account":"CREA ACCOUNT","login":"ACCEDI","have_account":"Hai già un account?","no_account":"Non hai un account?","welcome_login":"Bentornato","dashboard":"Dashboard","love_test":"Test d’amore","student":"Registro studente","teacher":"Registro insegnante","business":"Registro aziendale","money":"Gestione denaro","calculator":"Calcolatrice","ai":"Assistente IA","profile":"Il mio profilo","logout":"Esci","save":"Salva","description":"Descrizione / Nome","amount":"Importo","note":"Nota","history":"Registri precedenti","language":"Lingua","theme":"Tema","back":"Torna alla dashboard","password_hint":"Almeno 8 caratteri con maiuscola, minuscola, numero e simbolo.","send":"Invia","demo_ai":"Questo è un assistente demo. La connessione IA reale non è ancora disponibile.","quiz_hint":"Scegli una risposta per ogni argomento. È solo un quiz divertente.","care":"Vi prendete cura l’uno dell’altro?","trust":"Vi fidate l’uno dell’altro?","respect":"Vi rispettate?","talk":"Parlate apertamente?","result":"Mostra risultato","score":"Il tuo punteggio","yes":"Sì","sometimes":"A volte","no":"No","always":"Sempre","your_name":"Il tuo nome","enter_mobile":"Inserisci il numero","enter_password":"Inserisci la password","companion":"Il tuo compagno di vita"},
"tr": {"welcome":"Hoş geldiniz","create":"Yeni hesap oluştur","full_name":"Ad Soyad","mobile":"Cep telefonu","password":"Şifre","create_account":"HESAP OLUŞTUR","login":"GİRİŞ","have_account":"Zaten hesabın var mı?","no_account":"Hesabın yok mu?","welcome_login":"Tekrar hoş geldin","dashboard":"Kontrol Paneli","love_test":"Aşk Testi","student":"Öğrenci Defteri","teacher":"Öğretmen Defteri","business":"İş Defteri","money":"Para Yönetimi","calculator":"Hesap Makinesi","ai":"Yapay Zekâ Asistanı","profile":"Profilim","logout":"Çıkış","save":"Kaydet","description":"Açıklama / Ad","amount":"Tutar","note":"Not","history":"Önceki kayıtlar","language":"Dil","theme":"Tema","back":"Panele dön","password_hint":"En az 8 karakter; büyük, küçük harf, sayı ve sembol.","send":"Gönder","demo_ai":"Bu bir demo asistandır. Gerçek AI bağlantısı henüz eklenmedi.","quiz_hint":"Her konu için bir cevap seç. Bu sadece eğlenceli bir testtir.","care":"Birbirinizi önemsiyor musunuz?","trust":"Birbirinize güveniyor musunuz?","respect":"Birbirinize saygı duyuyor musunuz?","talk":"Açıkça konuşuyor musunuz?","result":"Sonucu göster","score":"Test puanın","yes":"Evet","sometimes":"Bazen","no":"Hayır","always":"Her zaman","your_name":"Adın","enter_mobile":"Telefon numarasını gir","enter_password":"Şifreyi gir","companion":"Hayat arkadaşın"},
"ko": {"welcome":"환영합니다","create":"새 계정 만들기","full_name":"이름","mobile":"휴대전화 번호","password":"비밀번호","create_account":"계정 만들기","login":"로그인","have_account":"이미 계정이 있나요?","no_account":"계정이 없나요?","welcome_login":"다시 오신 것을 환영합니다","dashboard":"대시보드","love_test":"사랑 테스트","student":"학생 장부","teacher":"교사 장부","business":"사업 장부","money":"자금 관리","calculator":"계산기","ai":"AI 도우미","profile":"내 프로필","logout":"로그아웃","save":"저장","description":"설명 / 이름","amount":"금액","note":"메모","history":"이전 기록","language":"언어","theme":"테마","back":"대시보드로 돌아가기","password_hint":"대문자, 소문자, 숫자, 기호를 포함한 8자 이상.","send":"보내기","demo_ai":"데모 도우미입니다. 실제 AI 연결은 아직 추가되지 않았습니다.","quiz_hint":"각 항목의 답을 선택하세요. 재미용 퀴즈입니다.","care":"서로를 챙기나요?","trust":"서로 믿나요?","respect":"서로 존중하나요?","talk":"솔직하게 대화하나요?","result":"결과 보기","score":"퀴즈 점수","yes":"예","sometimes":"가끔","no":"아니요","always":"항상","your_name":"이름","enter_mobile":"휴대전화 번호 입력","enter_password":"비밀번호 입력","companion":"당신의 인생 동반자"},
"id": {"welcome":"Selamat datang","create":"Buat akun baru","full_name":"Nama lengkap","mobile":"Nomor ponsel","password":"Kata sandi","create_account":"BUAT AKUN","login":"MASUK","have_account":"Sudah punya akun?","no_account":"Belum punya akun?","welcome_login":"Selamat datang kembali","dashboard":"Dasbor","love_test":"Tes cinta","student":"Buku siswa","teacher":"Buku guru","business":"Buku bisnis","money":"Pengelola uang","calculator":"Kalkulator","ai":"Asisten AI","profile":"Profil saya","logout":"Keluar","save":"Simpan","description":"Deskripsi / Nama","amount":"Jumlah","note":"Catatan","history":"Catatan sebelumnya","language":"Bahasa","theme":"Tema","back":"Kembali ke dasbor","password_hint":"Minimal 8 karakter dengan huruf besar, kecil, angka, dan simbol.","send":"Kirim","demo_ai":"Ini asisten demo. Koneksi AI sungguhan belum ditambahkan.","quiz_hint":"Pilih jawaban untuk setiap topik. Ini hanya kuis hiburan.","care":"Apakah kalian saling peduli?","trust":"Apakah kalian saling percaya?","respect":"Apakah kalian saling menghormati?","talk":"Apakah kalian berbicara terbuka?","result":"Lihat hasil","score":"Skor kuis Anda","yes":"Ya","sometimes":"Kadang-kadang","no":"Tidak","always":"Selalu","your_name":"Nama Anda","enter_mobile":"Masukkan nomor ponsel","enter_password":"Masukkan kata sandi","companion":"Pendamping hidup Anda"},
"ms": {"welcome":"Selamat datang","create":"Cipta akaun baharu","full_name":"Nama penuh","mobile":"Nombor telefon","password":"Kata laluan","create_account":"CIPTA AKAUN","login":"LOG MASUK","have_account":"Sudah ada akaun?","no_account":"Belum ada akaun?","welcome_login":"Selamat kembali","dashboard":"Papan pemuka","love_test":"Ujian cinta","student":"Buku pelajar","teacher":"Buku guru","business":"Buku perniagaan","money":"Pengurus wang","calculator":"Kalkulator","ai":"Pembantu AI","profile":"Profil saya","logout":"Log keluar","save":"Simpan","description":"Penerangan / Nama","amount":"Jumlah","note":"Nota","history":"Rekod terdahulu","language":"Bahasa","theme":"Tema","back":"Kembali ke papan pemuka","password_hint":"Sekurang-kurangnya 8 aksara dengan huruf besar, kecil, nombor dan simbol.","send":"Hantar","demo_ai":"Ini pembantu demo. Sambungan AI sebenar belum ditambah.","quiz_hint":"Pilih jawapan bagi setiap topik. Ini hanya kuiz santai.","care":"Adakah anda saling mengambil berat?","trust":"Adakah anda saling mempercayai?","respect":"Adakah anda saling menghormati?","talk":"Adakah anda berbual secara terbuka?","result":"Lihat keputusan","score":"Skor kuiz anda","yes":"Ya","sometimes":"Kadangkala","no":"Tidak","always":"Sentiasa","your_name":"Nama anda","enter_mobile":"Masukkan nombor telefon","enter_password":"Masukkan kata laluan","companion":"Teman hidup anda"},
"th": {"welcome":"ยินดีต้อนรับ","create":"สร้างบัญชีใหม่","full_name":"ชื่อเต็ม","mobile":"หมายเลขโทรศัพท์","password":"รหัสผ่าน","create_account":"สร้างบัญชี","login":"เข้าสู่ระบบ","have_account":"มีบัญชีแล้วใช่ไหม?","no_account":"ยังไม่มีบัญชี?","welcome_login":"ยินดีต้อนรับกลับ","dashboard":"แดชบอร์ด","love_test":"แบบทดสอบความรัก","student":"สมุดบัญชีนักเรียน","teacher":"สมุดบัญชีครู","business":"บัญชีธุรกิจ","money":"จัดการเงิน","calculator":"เครื่องคิดเลข","ai":"ผู้ช่วย AI","profile":"โปรไฟล์ของฉัน","logout":"ออกจากระบบ","save":"บันทึก","description":"รายละเอียด / ชื่อ","amount":"จำนวนเงิน","note":"หมายเหตุ","history":"รายการก่อนหน้า","language":"ภาษา","theme":"ธีม","back":"กลับไปแดชบอร์ด","password_hint":"อย่างน้อย 8 ตัวอักษร มีตัวพิมพ์ใหญ่ เล็ก ตัวเลข และสัญลักษณ์","send":"ส่ง","demo_ai":"นี่คือผู้ช่วยทดลอง ยังไม่ได้เชื่อมต่อ AI จริง","quiz_hint":"เลือกคำตอบแต่ละหัวข้อ เป็นแบบทดสอบเพื่อความสนุกเท่านั้น","care":"คุณใส่ใจซึ่งกันและกันไหม?","trust":"คุณไว้วางใจกันไหม?","respect":"คุณเคารพกันไหม?","talk":"คุณพูดคุยกันอย่างเปิดเผยไหม?","result":"ดูผลลัพธ์","score":"คะแนนแบบทดสอบ","yes":"ใช่","sometimes":"บางครั้ง","no":"ไม่","always":"เสมอ","your_name":"ชื่อของคุณ","enter_mobile":"กรอกหมายเลขโทรศัพท์","enter_password":"กรอกรหัสผ่าน","companion":"คู่ชีวิตของคุณ"},
"vi": {"welcome":"Chào mừng","create":"Tạo tài khoản mới","full_name":"Họ và tên","mobile":"Số điện thoại","password":"Mật khẩu","create_account":"TẠO TÀI KHOẢN","login":"ĐĂNG NHẬP","have_account":"Đã có tài khoản?","no_account":"Chưa có tài khoản?","welcome_login":"Chào mừng trở lại","dashboard":"Bảng điều khiển","love_test":"Kiểm tra tình yêu","student":"Sổ học sinh","teacher":"Sổ giáo viên","business":"Sổ kinh doanh","money":"Quản lý tiền","calculator":"Máy tính","ai":"Trợ lý AI","profile":"Hồ sơ của tôi","logout":"Đăng xuất","save":"Lưu","description":"Mô tả / Tên","amount":"Số tiền","note":"Ghi chú","history":"Bản ghi trước","language":"Ngôn ngữ","theme":"Giao diện","back":"Quay lại bảng điều khiển","password_hint":"Ít nhất 8 ký tự gồm chữ hoa, chữ thường, số và ký hiệu.","send":"Gửi","demo_ai":"Đây là trợ lý demo. Chưa kết nối AI thực tế.","quiz_hint":"Chọn câu trả lời cho mỗi mục. Đây chỉ là trò đố vui.","care":"Hai bạn có quan tâm nhau không?","trust":"Hai bạn có tin tưởng nhau không?","respect":"Hai bạn có tôn trọng nhau không?","talk":"Hai bạn có trò chuyện cởi mở không?","result":"Xem kết quả","score":"Điểm câu đố của bạn","yes":"Có","sometimes":"Đôi khi","no":"Không","always":"Luôn luôn","your_name":"Tên của bạn","enter_mobile":"Nhập số điện thoại","enter_password":"Nhập mật khẩu","companion":"Người đồng hành cuộc sống"},
"ur": {"welcome":"خوش آمدید","create":"نیا اکاؤنٹ بنائیں","full_name":"پورا نام","mobile":"موبائل نمبر","password":"پاس ورڈ","create_account":"اکاؤنٹ بنائیں","login":"لاگ ان","have_account":"پہلے سے اکاؤنٹ ہے؟","no_account":"اکاؤنٹ نہیں ہے؟","welcome_login":"واپس خوش آمدید","dashboard":"ڈیش بورڈ","love_test":"محبت کا ٹیسٹ","student":"طالب علم کی کتاب","teacher":"استاد کی کتاب","business":"کاروباری کھاتہ","money":"رقم کا انتظام","calculator":"کیلکولیٹر","ai":"AI معاون","profile":"میری پروفائل","logout":"لاگ آؤٹ","save":"محفوظ کریں","description":"تفصیل / نام","amount":"رقم","note":"نوٹ","history":"پچھلے ریکارڈ","language":"زبان","theme":"تھیم","back":"ڈیش بورڈ پر واپس","password_hint":"کم از کم 8 حروف، بڑے اور چھوٹے حروف، عدد اور علامت شامل ہوں۔","send":"بھیجیں","demo_ai":"یہ ڈیمو معاون ہے۔ حقیقی AI ابھی منسلک نہیں کیا گیا۔","quiz_hint":"ہر موضوع کے لیے جواب منتخب کریں۔ یہ صرف تفریحی کوئز ہے۔","care":"کیا آپ ایک دوسرے کا خیال رکھتے ہیں؟","trust":"کیا آپ ایک دوسرے پر اعتماد کرتے ہیں؟","respect":"کیا آپ ایک دوسرے کی عزت کرتے ہیں؟","talk":"کیا آپ کھل کر بات کرتے ہیں؟","result":"نتیجہ دیکھیں","score":"آپ کا کوئز اسکور","yes":"ہاں","sometimes":"کبھی کبھی","no":"نہیں","always":"ہمیشہ","your_name":"آپ کا نام","enter_mobile":"موبائل نمبر درج کریں","enter_password":"پاس ورڈ درج کریں","companion":"آپ کا ہم سفر"},
"ne": {"welcome":"स्वागत छ","create":"नयाँ खाता बनाउनुहोस्","full_name":"पूरा नाम","mobile":"मोबाइल नम्बर","password":"पासवर्ड","create_account":"खाता बनाउनुहोस्","login":"लगइन","have_account":"पहिले नै खाता छ?","no_account":"खाता छैन?","welcome_login":"फेरि स्वागत छ","dashboard":"ड्यासबोर्ड","love_test":"माया परीक्षण","student":"विद्यार्थी पासबुक","teacher":"शिक्षक पासबुक","business":"व्यापार खाता","money":"पैसा व्यवस्थापक","calculator":"क्याल्कुलेटर","ai":"AI सहायक","profile":"मेरो प्रोफाइल","logout":"लगआउट","save":"सुरक्षित गर्नुहोस्","description":"विवरण / नाम","amount":"रकम","note":"टिप्पणी","history":"अघिल्ला रेकर्ड","language":"भाषा","theme":"थिम","back":"ड्यासबोर्डमा फर्कनुहोस्","password_hint":"कम्तीमा ८ अक्षर: ठूला, साना, अंक र चिन्ह।","send":"पठाउनुहोस्","demo_ai":"यो डेमो सहायक हो। वास्तविक AI जडान गरिएको छैन।","quiz_hint":"हरेक विषयको उत्तर छान्नुहोस्। यो रमाइलो प्रश्नोत्तरी मात्र हो।","care":"के तपाईंहरू एकअर्काको ख्याल गर्नुहुन्छ?","trust":"के तपाईंहरू एकअर्कालाई विश्वास गर्नुहुन्छ?","respect":"के तपाईंहरू एकअर्कालाई सम्मान गर्नुहुन्छ?","talk":"के तपाईंहरू खुलेर कुरा गर्नुहुन्छ?","result":"नतिजा हेर्नुहोस्","score":"तपाईंको स्कोर","yes":"हो","sometimes":"कहिलेकाहीँ","no":"होइन","always":"सधैं","your_name":"तपाईंको नाम","enter_mobile":"मोबाइल नम्बर लेख्नुहोस्","enter_password":"पासवर्ड लेख्नुहोस्","companion":"तपाईंको जीवन साथी"}
}

def connect():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def setup_db():
    with connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                mobile TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                section TEXT NOT NULL,
                title TEXT NOT NULL,
                amount REAL DEFAULT 0,
                note TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        con.execute("""CREATE TABLE IF NOT EXISTS workspace_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, module TEXT NOT NULL,
            kind TEXT NOT NULL, title TEXT NOT NULL, data TEXT DEFAULT '{}', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id))""")
        con.execute("""CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, student_name TEXT NOT NULL,
            roll TEXT NOT NULL, day TEXT NOT NULL, present INTEGER NOT NULL DEFAULT 0,
            UNIQUE(user_id, roll, day), FOREIGN KEY(user_id) REFERENCES users(id))""")
        con.execute("""CREATE TABLE IF NOT EXISTS uploads (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, module TEXT NOT NULL,
            filename TEXT NOT NULL, original_name TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id))""")
        con.execute("""CREATE TABLE IF NOT EXISTS ai_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )""")
        con.execute("CREATE INDEX IF NOT EXISTS idx_ai_messages_user ON ai_messages(user_id, id)")

    con.execute("""CREATE TABLE IF NOT EXISTS business_customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        phone TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    columns = [r["name"] for r in con.execute("PRAGMA table_info(business_customers)").fetchall()]
    if "archived" not in columns:
        con.execute("ALTER TABLE business_customers ADD COLUMN archived INTEGER DEFAULT 0")
    con.execute("""CREATE TABLE IF NOT EXISTS business_transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        customer_id INTEGER NOT NULL,
        type TEXT NOT NULL,
        amount REAL NOT NULL DEFAULT 0,
        note TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(customer_id) REFERENCES business_customers(id)
    )""")
    con.execute("""CREATE TABLE IF NOT EXISTS business_transaction_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        transaction_id INTEGER NOT NULL,
        product_name TEXT NOT NULL,
        quantity REAL NOT NULL,
        unit TEXT NOT NULL,
        unit_price REAL NOT NULL,
        line_total REAL NOT NULL,
        FOREIGN KEY(transaction_id) REFERENCES business_transactions(id)
    )""")


setup_db()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    return redirect(url_for("register"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("full_name", "").strip()
        code = request.form.get("country_code", "+880").strip()
        number = re.sub(r"\s+", "", request.form.get("mobile_number", ""))
        password = request.form.get("password", "")

        if not name or not number or not password:
            flash("সব ঘর পূরণ করো।", "error")
            return render_template("register.html")
        if not number.isdigit() or len(number) < 6 or len(number) > 15:
            flash("সঠিক মোবাইল নম্বর দাও।", "error")
            return render_template("register.html")
        if not (len(password) >= 8 and re.search(r"[a-z]", password)
                and re.search(r"[A-Z]", password) and re.search(r"[0-9]", password)
                and re.search(r"[^A-Za-z0-9]", password)):
            flash("পাসওয়ার্ডে ৮ অক্ষর, বড় হাতের, ছোট হাতের, সংখ্যা ও চিহ্ন থাকতে হবে।", "error")
            return render_template("register.html")

        mobile = code + number
        try:
            with connect() as con:
                con.execute(
                    "INSERT INTO users(full_name, mobile, password_hash) VALUES(?,?,?)",
                    (name, mobile, generate_password_hash(password))
                )
            flash("অ্যাকাউন্ট তৈরি হয়েছে। এখন Login করো।", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("এই নম্বর দিয়ে আগে অ্যাকাউন্ট খোলা হয়েছে।", "error")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        code = request.form.get("country_code", "+880").strip()
        number = re.sub(r"\s+", "", request.form.get("mobile_number", ""))
        password = request.form.get("password", "")
        with connect() as con:
            user = con.execute("SELECT * FROM users WHERE mobile=?", (code + number,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            return redirect(url_for("dashboard"))
        flash("মোবাইল নম্বর অথবা পাসওয়ার্ড ভুল।", "error")
    return render_template("login.html")

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", name=session.get("user_name", "Friend"))

SECTIONS = {
    "student": ("Student Passbook", "শিক্ষার্থীর খাতা"),
    "teacher": ("Teacher Passbook", "শিক্ষকের খাতা"),
    "business": ("Business Book", "ব্যবসার হিসাব"),
    "money": ("Money Manager", "টাকার ব্যবস্থাপনা")
}

def add_item(module, kind, title, data):
    with connect() as con:
        con.execute("INSERT INTO workspace_items(user_id,module,kind,title,data) VALUES(?,?,?,?,?)",
                    (session["user_id"], module, kind, title, json.dumps(data, ensure_ascii=False)))

def get_items(module, kind=None):
    with connect() as con:
        if kind:
            rows=con.execute("SELECT * FROM workspace_items WHERE user_id=? AND module=? AND kind=? ORDER BY id DESC",
                             (session["user_id"],module,kind)).fetchall()
        else:
            rows=con.execute("SELECT * FROM workspace_items WHERE user_id=? AND module=? ORDER BY id DESC",
                             (session["user_id"],module)).fetchall()
    out=[]
    for r in rows:
        d=dict(r); d["data_obj"]=json.loads(d.get("data") or "{}") ; out.append(d)
    return out

@app.route("/section/<section>", methods=["GET","POST"])
@login_required
def section_page(section):
    if section not in SECTIONS: return redirect(url_for("dashboard"))
    return redirect(url_for("workspace", module=section))

@app.route("/workspace/<module>", methods=["GET","POST"])
@login_required
def workspace(module):
    if module not in SECTIONS: return redirect(url_for("dashboard"))
    uid=session["user_id"]
    if request.method == "POST":
        action=request.form.get("action", "save")
        if action == "canvas_save":
            raw=request.form.get("canvas_data", "")
            title=request.form.get("canvas_title", "Math drawing").strip() or "Math drawing"
            try:
                header, encoded=raw.split(",",1)
                if not header.startswith("data:image/png;base64") or len(encoded)>5_000_000: raise ValueError()
                stored=f"{uid}_{module}_{int(__import__('time').time()*1000)}_math.png"
                (UPLOAD_DIR/stored).write_bytes(base64.b64decode(encoded, validate=True))
                with connect() as con: con.execute("INSERT INTO uploads(user_id,module,filename,original_name) VALUES(?,?,?,?)",(uid,module,stored,title+".png"))
                flash("হাতে আঁকা পেজ সংরক্ষণ হয়েছে।", "success")
            except Exception: flash("ছবিটি সংরক্ষণ করা যায়নি। আবার চেষ্টা করো।", "error")
        elif action == "add_student":
            nm=request.form.get("student_name", "").strip()
            roll=request.form.get("roll", "").strip()
            if nm and roll:
                with connect() as con:
                    con.execute("INSERT OR IGNORE INTO students(user_id,student_name,roll) VALUES(?,?,?)",(uid,nm,roll))
                    row=con.execute("SELECT student_name FROM students WHERE user_id=? AND roll=?",(uid,roll)).fetchone()
                    if row and row["student_name"] != nm:
                        con.execute("UPDATE students SET student_name=? WHERE user_id=? AND roll=?",(nm,uid,roll))
                flash("শিক্ষার্থী সংরক্ষণ হয়েছে।", "success")
            else:
                flash("নাম ও রোল দুটোই লিখো।", "error")
        elif action == "delete_student":
            try: sid=int(request.form.get("id", "0"))
            except ValueError: sid=0
            with connect() as con:
                con.execute("DELETE FROM students WHERE id=? AND user_id=?",(sid,uid))
            flash("শিক্ষার্থীর নাম-রোল তালিকা থেকে মুছে ফেলা হয়েছে। পুরোনো হাজিরা রাখা হয়েছে।", "success")
        elif action == "attendance":
            day=request.form.get("day") or date.today().isoformat()
            marks=set(request.form.getlist("present[]"))
            with connect() as con:
                roster=con.execute("SELECT * FROM students WHERE user_id=? ORDER BY CAST(roll AS INTEGER),roll",(uid,)).fetchall()
                for student in roster:
                    present=1 if str(student["id"]) in marks else 0
                    con.execute("""INSERT INTO attendance(user_id,student_name,roll,day,present)
                        VALUES(?,?,?,?,?)
                        ON CONFLICT(user_id,roll,day) DO UPDATE SET
                        student_name=excluded.student_name,present=excluded.present""",
                        (uid,student["student_name"],student["roll"],day,present))
            flash("এই দিনের হাজিরা সংরক্ষণ হয়েছে।", "success")
        elif action == "customer_add":
            name = request.form.get("customer_name", "").strip()
            phone = request.form.get("customer_phone", "").strip()
            if name:
                with connect() as con:
                    con.execute(
                        "INSERT INTO business_customers(user_id,name,phone) VALUES(?,?,?)",
                        (uid, name, phone)
                    )
                flash("ক্রেতার নাম সংরক্ষণ হয়েছে।", "success")
            else:
                flash("ক্রেতার নাম লিখো।", "error")
        elif action == "customer_archive":
            try:
                cid = int(request.form.get("customer_id", "0"))
                with connect() as con:
                    cur = con.execute(
                        "UPDATE business_customers SET archived=1 WHERE id=? AND user_id=?",
                        (cid, uid)
                    )
                    if cur.rowcount:
                        flash("ক্রেতা আর্কাইভ হয়েছে। ইতিহাস সংরক্ষিত আছে।", "success")
                    else:
                        flash("ক্রেতাকে পাওয়া যায়নি।", "error")
            except (ValueError, TypeError):
                flash("সঠিক ক্রেতা নির্বাচন করো।", "error")
        elif action == "customer_restore":
            try:
                cid = int(request.form.get("customer_id", "0"))
                with connect() as con:
                    con.execute(
                        "UPDATE business_customers SET archived=0 WHERE id=? AND user_id=?",
                        (cid, uid)
                    )
                flash("ক্রেতা আবার সক্রিয় হয়েছে।", "success")
            except (ValueError, TypeError):
                flash("সঠিক ক্রেতা নির্বাচন করো।", "error")
        elif action == "ledger_purchase":
            try:
                cid = int(request.form.get("customer_id", "0"))
                names = request.form.getlist("product_name[]")
                quantities = request.form.getlist("quantity[]")
                units = request.form.getlist("unit[]")
                prices = request.form.getlist("unit_price[]")
                products = []
                total = 0.0
                for name, qty, unit, price in zip(names, quantities, units, prices):
                    name = name.strip()
                    if not name:
                        continue
                    q, pr = float(qty), float(price)
                    if q <= 0 or pr < 0:
                        raise ValueError()
                    line = q * pr
                    total += line
                    products.append((name, q, unit, pr, line))
                if not products:
                    raise ValueError()
                with connect() as con:
                    customer = con.execute(
                        "SELECT id FROM business_customers WHERE id=? AND user_id=?",
                        (cid, uid)
                    ).fetchone()
                    if not customer:
                        raise ValueError()
                    cur = con.execute(
                        "INSERT INTO business_transactions(user_id,customer_id,type,amount,note,created_at) VALUES(?,?,?,?,?,?)",
                        (uid, cid, "purchase", total, request.form.get("note","").strip(), datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
                    )
                    tid = cur.lastrowid
                    con.executemany(
                        "INSERT INTO business_transaction_items(transaction_id,product_name,quantity,unit,unit_price,line_total) VALUES(?,?,?,?,?,?)",
                        [(tid, *item) for item in products]
                    )
                flash("ক্রয়ের হিসাব ও বাকি সংরক্ষণ হয়েছে।", "success")
            except (ValueError, TypeError):
                flash("ক্রেতা, পণ্যের পরিমাণ ও দাম ঠিকভাবে দাও।", "error")
        elif action == "ledger_payment":
            try:
                cid = int(request.form.get("customer_id", "0"))
                amount = float(request.form.get("amount", "0"))
                if amount <= 0:
                    raise ValueError()
                with connect() as con:
                    customer = con.execute(
                        "SELECT id FROM business_customers WHERE id=? AND user_id=?",
                        (cid, uid)
                    ).fetchone()
                    if not customer:
                        raise ValueError()
                    con.execute(
                        "INSERT INTO business_transactions(user_id,customer_id,type,amount,note,created_at) VALUES(?,?,?,?,?,?)",
                        (uid, cid, "payment", amount, request.form.get("note","").strip(), datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
                    )
                flash("টাকা জমা সংরক্ষণ হয়েছে।", "success")
            except (ValueError, TypeError):
                flash("সঠিক ক্রেতা ও জমার পরিমাণ দাও।", "error")
        elif action == "upload":
            f=request.files.get("file")
            if f and f.filename and "." in f.filename:
                ext=f.filename.rsplit(".",1)[1].lower()
                if ext in ALLOWED_EXT:
                    safe=secure_filename(f.filename)[:80] or "upload"
                    stored=f"{uid}_{module}_{int(__import__('time').time()*1000)}_{safe}"
                    f.save(UPLOAD_DIR/stored)
                    with connect() as con: con.execute("INSERT INTO uploads(user_id,module,filename,original_name) VALUES(?,?,?,?)",(uid,module,stored,f.filename))
                    flash("ফাইল সংরক্ষণ হয়েছে।", "success")
                else: flash("এই ফাইলের ধরন গ্রহণযোগ্য নয়।", "error")
            else: flash("একটি ফাইল নির্বাচন করো।", "error")
        elif action == "delete_item":
            try: rid=int(request.form.get("id", "0"))
            except ValueError: rid=0
            with connect() as con: con.execute("DELETE FROM workspace_items WHERE id=? AND user_id=? AND module=?",(rid,uid,module))
            flash("আইটেম মুছে ফেলা হয়েছে।", "success")
        else:
            kind=request.form.get("kind", "note"); title=request.form.get("title", "").strip()
            data={k:v for k,v in request.form.items() if k not in ("action","kind","title")}
            if title:
                add_item(module,kind,title,data); flash("সংরক্ষণ হয়েছে।", "success")
            else: flash("নাম বা শিরোনাম লিখো।", "error")
        return redirect(url_for("workspace",module=module))
    selected_day=request.args.get("day") or date.today().isoformat()
    with connect() as con:
        students=con.execute("SELECT * FROM students WHERE user_id=? ORDER BY CAST(roll AS INTEGER),roll",(uid,)).fetchall() if module=="teacher" else []
        att=con.execute("SELECT * FROM attendance WHERE user_id=? AND day=? ORDER BY CAST(roll AS INTEGER),roll",(uid,selected_day)).fetchall() if module=="teacher" else []
        files=con.execute("SELECT * FROM uploads WHERE user_id=? AND module=? ORDER BY id DESC",(uid,module)).fetchall()
    items=get_items(module)
    # Finance summary for money and business modules
    profit_rows=get_items("money","profit")
    profit_data=[]
    for x in profit_rows:
        try: profit_data.append({"label":x["title"],"value":float(x["data_obj"].get("profit",0)) - float(x["data_obj"].get("loss",0))})
        except (TypeError,ValueError): pass
    business_rows=[]; business_total=0.0; purchase_total=0.0; payment_total=0.0; payment_monthly={}; payment_yearly={}
    if module == "business":
        for x in items:
            d=x["data_obj"]
            if x["kind"] == "stock":
                try:
                    initial=float(d.get("initial",0) or 0); sold=float(d.get("sold",0) or 0); price=float(d.get("price",0) or 0)
                    remaining=max(0,initial-sold); value=remaining*price; business_total+=value
                    business_rows.append({"title":x["title"],"initial":initial,"sold":sold,"remaining":remaining,"price":price,"value":value})
                except ValueError: pass
            elif x["kind"] == "purchase":
                try: purchase_total += float(d.get("quantity",0) or 0)*float(d.get("price",0) or 0)
                except ValueError: pass
    if module == "teacher":
        for x in items:
            if x["kind"] == "payment":
                try:
                    value=float(x["data_obj"].get("amount",0) or 0); payment_total += value
                    month=x["data_obj"].get("month", "")
                    if month:
                        payment_monthly[month]=payment_monthly.get(month,0)+value
                        year=month[:4]; payment_yearly[year]=payment_yearly.get(year,0)+value
                except ValueError: pass
    customers = []
    archived_customers = []
    customer_ledger = {}
    if module == "business":
        with connect() as con:
            all_customers = con.execute(
                "SELECT * FROM business_customers WHERE user_id=? ORDER BY name",
                (uid,)
            ).fetchall()
            customers = [c for c in all_customers if not c["archived"]]
            archived_customers = [c for c in all_customers if c["archived"]]
            for customer in all_customers:
                cid = customer["id"]
                transactions = con.execute(
                    "SELECT * FROM business_transactions WHERE user_id=? AND customer_id=? ORDER BY id DESC",
                    (uid, cid)
                ).fetchall()
                due = sum(float(t["amount"]) if t["type"] == "purchase" else -float(t["amount"]) for t in transactions)
                transaction_items = {}
                for transaction in transactions:
                    if transaction["type"] == "purchase":
                        transaction_items[transaction["id"]] = con.execute(
                            "SELECT * FROM business_transaction_items WHERE transaction_id=?",
                            (transaction["id"],)
                        ).fetchall()
                customer_ledger[cid] = {
                    "transactions": transactions,
                    "due": due,
                    "transaction_items": transaction_items
                }
    return render_template("workspace.html", customers=customers, archived_customers=archived_customers, customer_ledger=customer_ledger, module=module, heading=SECTIONS[module][1], items=items, attendance=att, students=students, selected_day=selected_day, files=files, profit_data=profit_data, business_rows=business_rows, business_total=business_total, purchase_total=purchase_total, payment_total=payment_total, payment_monthly=payment_monthly, payment_yearly=payment_yearly, now_day=date.today().isoformat())

@app.route("/uploads/<filename>")
@login_required
def uploaded_file(filename):
    from flask import send_from_directory, abort
    with connect() as con: row=con.execute("SELECT id FROM uploads WHERE user_id=? AND filename=?",(session["user_id"],filename)).fetchone()
    if not row: abort(404)
    return send_from_directory(UPLOAD_DIR, filename, as_attachment=False)

@app.route("/love-test", methods=["GET", "POST"])
@login_required
def love_test():
    score=None; percent=None; name1=""; name2=""; mode=request.values.get("mode","quiz")
    if request.method == "POST":
        mode=request.form.get("mode","quiz")
        if mode == "couple":
            name1=request.form.get("name1", "").strip(); name2=request.form.get("name2", "").strip()
            if not (3 <= len(name1) <= 15 and 3 <= len(name2) <= 15):
                flash("প্রতিটি নাম ৩ থেকে ১৫ অক্ষরের মধ্যে হতে হবে।", "error")
            else:
                pair=sorted([name1.casefold(),name2.casefold()])
                digest=hashlib.sha256((pair[0]+"|"+pair[1]+"|LifePartnerLove").encode("utf-8")).hexdigest()
                percent=35 + (int(digest[:8],16) % 66)
        else:
            answers=[request.form.get(x,"0") for x in ("care","trust","respect","talk")]
            try: score=sum(max(0,min(3,int(x))) for x in answers)*25
            except ValueError: score=0
    return render_template("love_test.html", score=score, percent=percent, name1=name1, name2=name2, mode=mode)

@app.route("/calculator")
@login_required
def calculator():
    return render_template("calculator.html")

@app.route("/ai", methods=["GET", "POST"])
@login_required
def ai():
    user_id = session.get("user_id")
    status = ""

    if request.method == "POST":
        content = request.form.get("question", "").strip()
        if content and len(content) <= 2000:
            with connect() as con:
                con.execute(
                    "INSERT INTO ai_messages (user_id, role, content) VALUES (?, ?, ?)",
                    (user_id, "user", content)
                )
            return redirect(url_for("ai"))
        status = "মেসেজ খালি রাখা যাবে না বা ২০০০ অক্ষরের বেশি হবে না।"

    with connect() as con:
        messages = con.execute(
            "SELECT role, content, created_at FROM ai_messages WHERE user_id=? ORDER BY id",
            (user_id,)
        ).fetchall()

    return render_template("ai.html", messages=messages, status=status)

@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html", name=session.get("user_name"), mobile=get_mobile())

def get_mobile():
    with connect() as con:
        row = con.execute("SELECT mobile FROM users WHERE id=?", (session["user_id"],)).fetchone()
    return row["mobile"] if row else ""

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.context_processor
def inject_language():
    code = session.get("language", "bn")
    if code not in TEXT:
        code = "bn"
    return {"t": TEXT[code], "languages": LANGUAGES, "language_code": code,
            "page_dir": "rtl" if code in ("ar", "ur") else "ltr"}

@app.route("/language/<code>")
def set_language(code):
    if code in LANGUAGES:
        session["language"] = code
    return redirect(request.referrer or url_for("dashboard"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)
