Life Partner – Updated Features

এই সংস্করণে যোগ হয়েছে:
- Love Test-এ Quiz এবং Couple Love Test আলাদা অপশন; নাম ৩–১৫ অক্ষর, একই দুই নাম/ক্রম বদলালে একই ফলাফল।
- Student Passbook: Gallery upload, বাংলা/English notebook, Math & Physics drawing pad, custom page ও page list।
- Teacher Passbook: ১০০ জন পর্যন্ত attendance form, date/roll, delete, student payment entry এবং month/year summaries, gallery, custom page।
- Business Book: stock, sold, remaining, price, stock value, purchase entries, custom pages ও page list।
- Money Manager: business ideas, daily profit/loss entries and chart, general wellbeing tips, habit notes।

Termux:
1. Existing app বন্ধ করতে Ctrl+C চাপো।
2. ZIP extract করো: unzip -o LifePartner_Updated_Features.zip -d LP20
3. Existing project folder-এর database ফাইল মুছবে না। নতুন ZIP-এ database রাখা হয়নি।
4. cd LP20/LifePartner এবং python app.py চালাও।

গুরুত্বপূর্ণ:
- পুরোনো database/life_partner.db রেখে দিলে আগের account থাকবে।
- নতুন media uploads project-এর uploads ফোল্ডারে থাকবে।
- AI Assistant এখনো demo; বাস্তব AI API যুক্ত নয়।
- নতুন feature-এর কিছু label এখন বাংলা; ২০ ভাষার পূর্ণ অনুবাদ পরে বাড়াতে হবে।
- এটি local development app; public internet-এ deploy করার আগে security review দরকার।
