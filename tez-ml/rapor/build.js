const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun,
  HeadingLevel, AlignmentType, WidthType, ShadingType, BorderStyle, LevelFormat,
  PageOrientation, Footer, PageNumber, TableOfContents, PageBreak,
} = require("docx");

const D = JSON.parse(fs.readFileSync(path.join(__dirname, "data.json"), "utf8"));
const FIG = "/home/user/ChromeExt1/tez-ml/outputs/sekiller/";
const OUT = process.argv[2];

const FONT = "Arial";
const BLUE = "1F3864";
const PORTRAIT_W = 9638;   // A4, 2 cm kenar boşluğu
const LANDSCAPE_W = 14570;

// ---------- yardımcılar ----------
const runs = (text, o = {}) => {
  // **kalın** işaretlerini destekler
  const parts = String(text).split(/(\*\*[^*]+\*\*)/g).filter(Boolean);
  return parts.map(p => p.startsWith("**")
    ? new TextRun({ text: p.slice(2, -2), bold: true, ...o })
    : new TextRun({ text: p, ...o }));
};
const P = (text, o = {}) => new Paragraph({ children: runs(text, o.run || {}), spacing: { after: 120, line: 300 }, alignment: o.align, ...(o.para || {}) });
const H1 = t => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = t => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const H3 = t => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const B = (text, level = 0) => new Paragraph({ numbering: { reference: "madde", level }, children: runs(text), spacing: { after: 80, line: 280 } });
const N = (text, instance = 1) => new Paragraph({ numbering: { reference: "sayi", level: 0, instance }, children: runs(text), spacing: { after: 80, line: 280 } });
const N2 = t => N(t, 2);
const Cap = t => new Paragraph({ children: runs(t, { italics: true, size: 18, color: "404040" }), spacing: { before: 60, after: 200 } });
const Note = t => new Paragraph({ children: runs(t, { size: 17, color: "555555" }), spacing: { before: 40, after: 200 } });
const BR = () => new Paragraph({ children: [new PageBreak()] });

const border = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
const borders = { top: border, bottom: border, left: border, right: border };

function table(cols, rows, widths, o = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const size = o.size || 16;
  const cell = (txt, w, header, opts = {}) => new TableCell({
    borders, width: { size: w, type: WidthType.DXA },
    shading: header ? { fill: BLUE, type: ShadingType.CLEAR, color: "auto" }
      : (opts.fill ? { fill: opts.fill, type: ShadingType.CLEAR, color: "auto" } : undefined),
    margins: { top: 40, bottom: 40, left: 70, right: 70 },
    children: [new Paragraph({
      alignment: opts.align || AlignmentType.LEFT,
      children: [new TextRun({ text: String(txt ?? ""), bold: header || opts.bold, size, color: header ? "FFFFFF" : "000000", font: FONT })],
    })],
  });
  const trs = [new TableRow({ tableHeader: true, children: cols.map((c, i) => cell(c, widths[i], true)) })];
  rows.forEach((r, ri) => {
    const style = o.rowStyle ? o.rowStyle(r, ri) : {};
    trs.push(new TableRow({
      cantSplit: true,
      children: r.map((c, i) => cell(c, widths[i], false, {
        ...style, align: i >= (o.numFrom ?? 99) ? AlignmentType.CENTER : AlignmentType.LEFT,
      })),
    }));
  });
  return new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, rows: trs });
}

function img(file, w, h) {
  return new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 },
    children: [new ImageRun({ type: "png", data: fs.readFileSync(FIG + file), transformation: { width: w, height: h },
      altText: { title: file, description: file, name: file } })],
  });
}

const OC = { siddetli_agri: "Şiddetli ağrı", gec_agri: "3. gün ağrısı", trismus: "Trismus" };
const FS = { A_ameliyat_oncesi: "Model A", B_tum_degiskenler: "Model B" };
const fmtP = p => { const v = parseFloat(p); return v < 0.001 ? "<0.001" : v.toFixed(3); };

// ---------- içerik ----------
const ch = [];

// Kapak
ch.push(new Paragraph({ spacing: { before: 2400, after: 200 }, alignment: AlignmentType.CENTER,
  children: [new TextRun({ text: "GÖMÜLÜ 20 YAŞ DİŞİ ÇEKİMİ SONRASI KOMPLİKASYON RİSKİNİN YAPAY ZEKA İLE DEĞERLENDİRİLMESİ", bold: true, size: 36, color: BLUE, font: FONT })] }));
ch.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 600 },
  children: [new TextRun({ text: "Evaluation of Complication Risk After Impacted Third Molar Extraction Using Artificial Intelligence", italics: true, size: 24, font: FONT })] }));
ch.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
  children: [new TextRun({ text: "Pilot Veri Analizi – Bulgular Raporu", bold: true, size: 30, font: FONT })] }));
ch.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1200 },
  children: [new TextRun({ text: "Aralık 2026", size: 24, font: FONT })] }));
ch.push(P(`Bu rapor, çalışma veri setinin ilk ${D.n_total} kaydı (ameliyat sonrası takibi tamamlanmış ${D.n_fu} hasta) üzerinde yapılan veri temizleme, tanımlayıcı istatistik, makine öğrenmesi modellemesi ve risk faktörü analizlerinin bulgularını içerir. Tüm analizler anonimleştirilmiş veriyle yapılmıştır; raporda hasta kimliğine ait bilgi yoktur.`, { align: AlignmentType.CENTER, run: { size: 20, color: "404040" } }));
ch.push(BR());

// İçindekiler
ch.push(new Paragraph({ children: [new TextRun({ text: "İçindekiler", bold: true, size: 30, color: BLUE, font: FONT })], spacing: { after: 200 } }));
ch.push(new TableOfContents("İçindekiler", { hyperlink: true, headingStyleRange: "1-2" }));
ch.push(Note("Not: İçindekiler tablosu Word'de dosya açılınca güncellenir. Güncellenmezse tabloya sağ tıklayıp \"Alanı Güncelleştir\" seçeneğini kullanın."));
ch.push(BR());

// 1. Özet
ch.push(H1("1. Özet"));
ch.push(P(`Çalışmanın amacı, gömülü 20 yaş dişi çekimi sonrası komplikasyonları demografik, klinik, radyolojik ve cerrahi değişkenlerle makine öğrenmesi yöntemleri kullanarak tahmin etmek ve risk faktörlerinin önem derecelerini belirlemektir. Bu pilot analizde ${D.n_total} işlem kaydı incelenmiş, ameliyat sonrası takibi tamamlanmış ${D.n_fu} hasta modellemeye alınmıştır.`));
ch.push(P("**Ana bulgular:**"));
ch.push(B("**Komplikasyon sıklığı:** Şiddetli ağrı (herhangi bir gün VAS ≥ 7) %59, 3. günde süren ağrı (VAS ≥ 4) %58, trismus %17. Alveolit (1), parestezi (2), kanama (1), enfeksiyon (0) ve sinüs komplikasyonu (0) modellemeye yetmeyecek kadar nadirdir."));
ch.push(B("**Model performansı:** Lineer, lineer olmayan, topluluk ve derin tablo yöntemlerinden oluşan 10 modelin hiçbiri klinik kullanım için yeterli tahmin gücüne ulaşmamıştır. En iyi ROC-AUC değerleri yaklaşık 0.60'tır (şiddetli ağrıda lojistik regresyon 0.60; trismusta XGBoost 0.62)."));
ch.push(B("**Basit modeller öne çıkmıştır:** Şiddetli ağrıda lojistik regresyon en iyi modeller arasındadır. Destek vektör makinesi, yapay sinir ağı ve TabM ondan anlamlı olarak kötüdür. Derin tablo modelleri (RealMLP, TabM, DANets) bu örneklem büyüklüğünde klasik yöntemlerin gerisinde kalmıştır."));
ch.push(B("**Tutarlı tek risk faktörü anatomik komşuluktur:** Kökün mandibular kanal veya maksiller sinüs ile ilişkisi; tek değişkenli analizde (p = 0.010), lojistik regresyonda ve tüm modellerin önem analizinde şiddetli ağrı için birinci sırada çıkmıştır. Trismus için de ilk sıradadır."));
ch.push(B("**Keşif bulguları:** Ameliyat süresi ve irrigasyon miktarı (şiddetli ağrı), BMI ve yaş (trismus) bazı modellerde öne çıkmıştır; ancak kararlılıkları düşüktür ve keşif bulgusu olarak yorumlanmalıdır."));
ch.push(B("**Örneklem yetersizdir:** Takibi eksik 57 kaydın büyük bölümü maksiller dişlerdir; mevcut analiz ağırlıklı olarak mandibular dişleri temsil etmektedir. Güvenilir bir karar destek modeli için çok daha büyük (yaklaşık 700–1000+ hasta) bir örneklem gerekir."));
ch.push(P("**Sonuç:** Pilot veride anatomik komşuluk, postoperatif şiddetli ağrı için tutarlı tek risk faktörüdür. Modellerin klinik kullanıma uygun tahmin gücüne ulaşması için örneklemin genişletilmesi, takiplerin tamamlanması ve dış doğrulama gereklidir."));
ch.push(BR());

// 2. Amaç
ch.push(H1("2. Çalışmanın Amacı ve Kapsamı"));
ch.push(P("Üçüncü molar dişlerin çekimi en sık uygulanan ağız cerrahisi işlemidir ve inferior alveolar sinir hasarı, maksiller sinüs perforasyonu, şiddetli ağrı, şişlik, trismus ve alveolit gibi komplikasyonlarla ilişkilidir. Komplikasyon riskinin cerrahi öncesinde objektif olarak tahmin edilmesi klinik karar vermeyi ve hasta bilgilendirmesini iyileştirebilir."));
ch.push(P("Bu çalışmanın hedefleri:"));
ch.push(N("Postoperatif komplikasyonların (ağrı, trismus, alveolit, enfeksiyon) makine öğrenmesi yöntemleriyle tahmin edilmesi,"));
ch.push(N("Komplikasyon gelişiminde etkili demografik, klinik, radyolojik ve cerrahi risk faktörlerinin önem derecelerinin belirlenmesi,"));
ch.push(N("Cerrahlara operasyon öncesi rehberlik edecek bir karar destek sistemi için temel oluşturulması."));

// 3. Veri seti
ch.push(H1("3. Veri Seti ve Veri Hazırlığı"));
ch.push(H2("3.1 Veri setinin yapısı"));
ch.push(P(`Veri setinde her satır bir diş çekimini temsil eder. Toplam ${D.n_total} işlem kaydı vardır; ${D.n_fu} kaydın ameliyat sonrası takibi (7 günlük VAS, analjezik kullanımı ve komplikasyon bilgisi) tamamdır. Değişkenler dört gruptadır:`));
ch.push(B("**Ameliyat öncesi:** yaş, cinsiyet, boy, kilo, BMI, tansiyon, sistemik hastalık, sigara, oral hijyen."));
ch.push(B("**Radyografik:** Pell-Gregory sınıf ve pozisyonu, Winter sınıflaması, kök morfolojisi, anatomik komşuluk, çene."));
ch.push(B("**Cerrahi:** operasyon süresi, flep tasarımı, kemik kaldırma, diş bölme, irrigasyon miktarı, kapama tipi, hekim tecrübesi."));
ch.push(B("**Ameliyat sonrası:** 1–7. gün VAS ağrı puanı, 1–7. gün analjezik sayısı, enfeksiyon, trismus, alveolit, parestezi, kanama, sinüs komplikasyonu, diğer."));
ch.push(H2("3.2 Veri temizleme"));
ch.push(P("Analiz öncesinde veri seti anonimleştirilmiş (ad-soyad ve TC yerine hasta kodu), yazım farklılıkları birleştirilmiş ve hatalı girişler düzeltilmiştir. Tüm değişiklikler kayıt altına alınmıştır (temiz veri dosyasındaki \"Değişiklik Günlüğü\" sayfası). Yapılan düzeltmelerin özeti:"));
ch.push(table(["Düzeltme türü", "Sayı"], D.log_counts, [7600, 2038], { size: 18, numFrom: 1 }));
ch.push(Cap("Tablo 3.1. Veri temizleme sırasında yapılan düzeltmeler."));
ch.push(P("Önemli düzeltmeler: 15 kayıtta santimetre olarak girilmiş boy metreye çevrildi ve BMI tüm kayıtlar için boy ve kilodan yeniden hesaplandı; Winter sınıflamasındaki 15 farklı yazım 5 kategoriye indirildi; yanlışlıkla eklenmiş bir satır silindi; iki tansiyon değeri araştırmacı onayıyla düzeltildi."));
ch.push(H2("3.3 Veri kalitesi açısından dikkat edilecek noktalar"));
ch.push(B("**Takip eksikliği:** 57 kaydın ameliyat sonrası takibi eksiktir. Eksik takip maksiller dişlerde belirgin şekilde fazladır (22 maksiller dişin 16'sı; mandibulada 117'nin 38'i; p < 0.001). Bu nedenle modelleme verisi (88 hasta) ağırlıklı olarak mandibular dişlerden (79/88) oluşmaktadır."));
ch.push(B("**Yaş:** 17 hasta 18 yaşından küçüktür (14–17 yaş); dahil etme kriterleri açısından kontrol edilmelidir."));
ch.push(B("**Eksik günler:** İki kayıtta VAS ve analjezik verisi 7 gün yerine 5–6 gün girilmiştir."));
ch.push(B("**Pell-Gregory:** Maksiller dişlerin çoğunda yalnızca pozisyon (A/B/C) girilmiş, sınıf numarası yoktur."));
ch.push(B("**Hekim tecrübesi:** Kayıtların neredeyse tamamı B grubudur (125'e karşı 8 A); bu değişken modellemeye alınmamıştır."));

// 4. Yöntem
ch.push(H1("4. Yöntem"));
ch.push(H2("4.1 Sonuç değişkenleri"));
ch.push(P("Sonuç tanımları analizden önce sabitlenmiştir:"));
ch.push(B("**Ana sonuç – Şiddetli postoperatif ağrı:** 7 gün içinde herhangi bir günde VAS ≥ 7."));
ch.push(B("**İkincil sonuç – 3. günde süren ağrı:** 3. gün VAS ≥ 4."));
ch.push(B("**İkincil sonuç – Trismus:** var/yok."));
ch.push(B("Alveolit, enfeksiyon, parestezi, kanama ve sinüs komplikasyonu vaka sayısı yetersiz olduğundan yalnızca tanımlayıcı olarak raporlanmıştır."));
ch.push(H2("4.2 Açıklayıcı değişken setleri"));
ch.push(B("**Model A (ameliyat öncesi):** yaş, cinsiyet, BMI, sigara, sistemik hastalık, oral hijyen, Pell-Gregory sınıf ve pozisyonu, Winter sınıflaması, kök morfolojisi, anatomik komşuluk, çene. Karar destek amacına uygun olan settir; yalnızca operasyondan önce bilinen bilgileri içerir."));
ch.push(B("**Model B (tüm değişkenler):** Model A'ya ek olarak operasyon süresi, flep tasarımı, kemik kaldırma, diş bölme, irrigasyon miktarı ve kapama. Risk faktörlerinin bütüncül değerlendirilmesi içindir."));
ch.push(P("Az görülen Winter kategorileri (distoangular 3, bukkolingual 1) \"Diğer\" altında birleştirilmiştir."));
ch.push(H2("4.3 Veri hazırlığı"));
ch.push(P("Eksik değerler sürekli ve sıralı değişkenlerde medyanla, kategoriklerde en sık değerle doldurulmuştur. Kategorik değişkenler 0/1 sütunlara açılmış, sayısal değişkenler (ağaç tabanlı modeller hariç) standartlaştırılmıştır. Bu adımların tümü model ile birlikte tek bir işlem zinciri içinde çalışır; böylece her çapraz doğrulama bölmesinde yalnızca eğitim verisinden öğrenilir ve test verisinden bilgi sızmaz. Sınıf dengesizliği için sınıf ağırlıklandırması (veya eşdeğeri olan önsel olasılık düzeltmesi) kullanılmış, SMOTE gibi yapay örnek üretimi kullanılmamıştır."));
ch.push(H2("4.4 Modeller"));
ch.push(table(["Grup", "Model", "Ayar araması"], [
  ["Referans", "Ortalama risk (herkese aynı risk)", "–"],
  ["Lineer", "Lojistik Regresyon (L2 / elastic net / L1)", "Ceza gücü, L1 oranı"],
  ["Lineer", "Destek Vektör Makinesi", "Çekirdek (lineer/RBF), C, gamma"],
  ["Lineer olmayan", "Karar Ağacı", "Derinlik, yaprak büyüklüğü"],
  ["Lineer olmayan", "Yapay Sinir Ağı (MLP)", "Gizli katman, ağırlık cezası"],
  ["Lineer olmayan", "K En Yakın Komşu", "Komşu sayısı, ağırlık"],
  ["Topluluk", "Rastgele Orman", "Derinlik, yaprak büyüklüğü"],
  ["Topluluk", "XGBoost", "Derinlik, öğrenme hızı, min. çocuk ağırlığı"],
  ["Derin tablo", "RealMLP (pytabkit)", "Yazarların önerdiği varsayılan ayarlar"],
  ["Derin tablo", "TabM (pytabkit)", "Yazarların önerdiği varsayılan ayarlar"],
  ["Derin tablo", "DANets (pytorch-tabular)", "Varsayılan ayarlar"],
], [2000, 3900, 3738], { size: 17 }));
ch.push(Cap("Tablo 4.1. Değerlendirilen modeller."));
ch.push(H2("4.5 Doğrulama yöntemi"));
ch.push(P("Küçük örneklem nedeniyle ayrı test seti ayrılmamış, **iç içe tekrarlı çapraz doğrulama** kullanılmıştır: dış döngüde 5 parçalı bölme 10 kez tekrarlanmış (modelin başarısının ölçümü), iç döngüde 3 parçalı bölme ile model ayarları ROC-AUC'ye göre seçilmiştir. Bölmeler sonuç oranını korur ve aynı hastanın kayıtlarını aynı parçada tutar. Ölçütler her tekrarda 88 hastanın tamamının dış-parça tahminleri üzerinden hesaplanmış ve 10 tekrarın ortalaması raporlanmıştır. %95 güven aralıkları bootstrap yöntemiyle hesaplanmıştır."));
ch.push(H2("4.6 Başarı ölçütleri"));
ch.push(table(["Ölçüt", "Açıklama"], [
  ["Doğruluk (Accuracy)", "Tüm tahminlerin doğru olan oranı"],
  ["Dengeli doğruluk", "Duyarlılık ve özgüllüğün ortalaması"],
  ["Kesinlik (Precision)", "\"Riskli\" denenlerin gerçekten riskli olan oranı"],
  ["Duyarlılık (Recall)", "Gerçek risklilerin yakalanan oranı"],
  ["Özgüllük", "Risksizlerin doğru ayrılan oranı"],
  ["F1 skoru", "Kesinlik ve duyarlılığın harmonik ortalaması"],
  ["ROC-AUC (ana ölçüt)", "Riskli ve risksizi ayırma gücü (0.5 = şans, 1 = kusursuz)"],
  ["PR-AUC", "Kesinlik-duyarlılık eğrisi altı alan; nadir sonuçlarda daha bilgilendirici"],
  ["Brier skoru", "Olasılık tahminlerinin hatası (düşük = iyi)"],
], [3000, 6638], { size: 17 }));
ch.push(Cap("Tablo 4.2. Başarı ölçütleri. Eşiğe bağlı ölçütler 0.5 eşiğiyle (sınıf ağırlıklı olasılıklar) hesaplanmıştır."));
ch.push(P("Nadir sonuçlarda doğruluk tek başına yanıltıcıdır: örneğin trismusta herkese \"trismus olmayacak\" diyen bir model %83 doğruluk alır ama hiçbir vakayı yakalamaz. Bu nedenle ROC-AUC ana ölçüt olarak alınmış, F1, duyarlılık ve PR-AUC birlikte değerlendirilmiştir."));
ch.push(H2("4.7 İstatistiksel karşılaştırma ve risk faktörü analizi"));
ch.push(B("**Tanımlayıcı istatistik:** Sürekli değişkenler medyan (çeyrekler arası aralık) ve Mann-Whitney U testiyle; kategorik değişkenler n (%) ve Fisher kesin testi (2×2) veya Fisher-Freeman-Halton testiyle (büyük tablolar) karşılaştırılmıştır."));
ch.push(B("**Model karşılaştırması:** Her modelin AUC'si şans düzeyine (0.5) karşı ve lojistik regresyona karşı eşleştirilmiş bootstrap (2000 örnek) ile test edilmiştir. Referans modelin AUC'si çapraz doğrulamada yapısal olarak 0.5'in biraz altında çıktığından karşılaştırmalar referansa değil 0.5'e göre yapılmıştır."));
ch.push(B("**Permütasyon önemi:** Lojistik regresyon, rastgele orman ve XGBoost için 50 bölmenin her birinde test verisindeki değişken değerleri karıştırılarak AUC'deki düşüş ölçülmüştür. Kararlılık, değişkenin bölmelerde ilk 3'te yer alma yüzdesiyle değerlendirilmiştir."));
ch.push(B("**SHAP:** Tüm veriyle kurulan modellerde her değişkenin tahmine katkısının yönü ve büyüklüğü gösterilmiştir."));
ch.push(BR());

// 5. Bulgular – tanımlayıcı
ch.push(H1("5. Bulgular"));
ch.push(H2("5.1 Hasta özellikleri"));
ch.push(P(`Tablo 5.1'de tüm kayıtların (n = ${D.n_total}) özellikleri, takibi tamamlanan ve eksik kalan hastalar karşılaştırmalı olarak verilmiştir. İki grup arasında çene (p < 0.001) ve Winter sınıflaması (p = 0.023) dağılımı farklıdır: takibi eksik kalanlar arasında maksiller dişler belirgin olarak fazladır.`));
const t1 = D.tablo1;
ch.push(table(["Değişken", "Kategori", "Toplam", "Takip tamam", "Takip eksik", "p", "Test", "Eksik"],
  t1.rows.map(r => r.slice(0, 8)), [2300, 1900, 1050, 1050, 1050, 650, 1088, 550],
  { size: 15, numFrom: 2, rowStyle: r => (r[0] && r[0] !== "n") ? { bold: true, fill: "EDF2F9" } : {} }));
ch.push(Cap("Tablo 5.1. Tüm kayıtların özellikleri; takibi tamamlanan ve eksik kalan hastaların karşılaştırması. Sürekli değişkenler medyan (ÇAA), kategorikler n (%)."));

ch.push(H2("5.2 Komplikasyonların sıklığı"));
ch.push(table(["Sonuç", "n", "Var", "Oran (%)"], D.dagilim, [5600, 1300, 1300, 1438], { size: 17, numFrom: 1 }));
ch.push(Cap("Tablo 5.2. Takibi tamamlanan hastalarda (n = 88) komplikasyonların sıklığı."));
ch.push(table(["Gün", "VAS ort.", "VAS SS", "VAS medyan", "Analjezik ort.", "Analjezik SS"], D.gunluk, [1200, 1600, 1500, 1700, 1900, 1738], { size: 17, numFrom: 0 }));
ch.push(Cap("Tablo 5.3. Günlere göre ağrı (VAS) ve analjezik kullanımı."));
ch.push(P("Ağrı 1. günde en yüksektir (ortalama VAS 5.9) ve 7. güne doğru düzenli olarak azalır (0.65). Analjezik kullanımı 2. günde en yüksektir (günde ortalama 1.8)."));

ch.push(H2("5.3 Tek değişkenli analizler"));
ch.push(P("Şiddetli ağrı ile anlamlı ilişkili tek değişken **anatomik komşuluktur** (p = 0.010). Şiddetli ağrı yaşayanların %44'ünde yüksek riskli komşuluk (projeksiyon/kortikal sınır kaybı) varken, yaşamayanlarda bu oran %17'dir. 3. gün ağrısı ve trismus için anlamlı değişken bulunmamıştır; trismusta anatomik komşuluk aynı yönde bir eğilim göstermektedir (yüksek riskli komşuluk %53'e karşı %29; p = 0.167). Tablo 5.4 şiddetli ağrı için tüm karşılaştırmaları verir; diğer sonuçların tabloları Ek-1'dedir."));
const t2 = D.t2_siddetli_agri;
ch.push(table(["Değişken", "Kategori", "Toplam", "Yok", "Var", "p", "Test", "Eksik"],
  t2.rows.map(r => r.slice(0, 8)), [2300, 1900, 1050, 1050, 1050, 650, 1088, 550],
  { size: 15, numFrom: 2, rowStyle: r => (r[0] && r[0] !== "n") ? { bold: true, fill: "EDF2F9" } : {} }));
ch.push(Cap("Tablo 5.4. Şiddetli ağrı (herhangi bir gün VAS ≥ 7) olan ve olmayan hastaların karşılaştırması (n = 88)."));
ch.push(BR());

// 5.4 Model performansı – AUC özet
ch.push(H2("5.4 Model performansı"));
ch.push(P("Tablo 5.5'te tüm modellerin ROC-AUC değerleri ve %95 güven aralıkları verilmiştir. Kalın satırlar şanstan anlamlı olarak iyi (p < 0.05) sonuçları gösterir."));
const keys = [];
for (const oc of ["siddetli_agri", "gec_agri", "trismus"]) for (const fs of ["A_ameliyat_oncesi", "B_tum_degiskenler"]) keys.push([oc, fs]);
const aucRows = D.order.map(m => [m, ...keys.map(([oc, fs]) => {
  const v = D.auc[`${oc}|${fs}|${m}`]; return v ? `${v[0]} (${v[1]})${parseFloat(v[2]) < 0.05 ? " *" : ""}` : "";
})]);
ch.push(table(["Model", "Şid. ağrı A", "Şid. ağrı B", "3. gün ağrı A", "3. gün ağrı B", "Trismus A", "Trismus B"],
  aucRows, [2068, 1262, 1262, 1262, 1262, 1261, 1261], { size: 14, numFrom: 1 }));
ch.push(Cap("Tablo 5.5. Modellerin ROC-AUC değerleri (%95 GA). A: ameliyat öncesi değişkenler, B: tüm değişkenler. * Şansa (AUC = 0.5) karşı p < 0.05."));
ch.push(P("**Yorum:**"));
ch.push(B("**Şiddetli ağrı:** En iyi modeller lojistik regresyon (0.58–0.60), K en yakın komşu (0.58–0.59) ve XGBoost (0.58)'tir. Yalnızca Model B lojistik regresyon şanstan anlamlı olarak iyidir (p = 0.044)."));
ch.push(B("**3. gün ağrısı:** Tüm modeller şans düzeyindedir (0.41–0.53); mevcut değişkenlerle bu sonuç tahmin edilememektedir."));
ch.push(B("**Trismus:** Model A'da XGBoost (0.62, p = 0.034) ve karar ağacı (0.59, p = 0.037) şanstan anlamlı olarak iyidir; ancak aynı modeller Model B'de şans düzeyine düşmektedir. Bu kararsızlık, 15 vakaya dayanan sonucun tesadüfi olabileceğini düşündürmektedir."));
ch.push(B("**Çoklu karşılaştırma:** Toplam 66 model-sonuç kombinasyonu test edilmiştir; bu sayıda testte yaklaşık 3 sonucun tesadüfen p < 0.05 çıkması beklenir. Şanstan anlamlı çıkan 3 sonuç bu nedenle keşif bulgusu olarak yorumlanmalıdır."));
ch.push(img("auc_siddetli_agri.png", 640, 267));
ch.push(Cap("Şekil 5.1. Şiddetli ağrı: modellerin ROC-AUC değerleri ve %95 güven aralıkları. Kesikli çizgi şans düzeyidir."));
ch.push(img("auc_trismus.png", 640, 267));
ch.push(Cap("Şekil 5.2. Trismus: modellerin ROC-AUC değerleri ve %95 güven aralıkları."));
ch.push(img("auc_gec_agri.png", 640, 267));
ch.push(Cap("Şekil 5.3. 3. gün ağrısı: modellerin ROC-AUC değerleri ve %95 güven aralıkları."));

ch.push(H2("5.5 Modellerin birbiriyle karşılaştırılması"));
ch.push(P("Lojistik regresyondan anlamlı olarak farklı bulunan modeller (eşleştirilmiş bootstrap, p < 0.05):"));
ch.push(table(["Sonuç", "Set", "Model", "AUC farkı", "Farkın %95 GA", "p"],
  D.comp_sig.map(r => [OC[r[0]], FS[r[1]], r[2], (parseFloat(r[3]) > 0 ? "+" : "") + r[3], r[4], fmtP(r[5])]),
  [1700, 1200, 2700, 1300, 1600, 1138], { size: 17, numFrom: 3 }));
ch.push(Cap("Tablo 5.6. Lojistik regresyona göre AUC farkı anlamlı olan modeller. Negatif fark lojistik regresyondan kötü olduğunu gösterir."));
ch.push(P("Şiddetli ağrıda destek vektör makinesi, yapay sinir ağı ve TabM lojistik regresyondan anlamlı olarak kötüdür; hiçbir model lojistik regresyondan anlamlı olarak iyi değildir. Trismusta XGBoost (Model A) ve karar ağacı (Model B) lojistik regresyondan iyidir; ancak bu sonucun kaynağı lojistik regresyonun trismusta neredeyse hiç değişken seçmemesidir."));

ch.push(H2("5.6 Derin tablo modelleri"));
ch.push(P("RealMLP, TabM ve DANets hiçbir sonuçta şanstan anlamlı olarak iyi değildir ve klasik modellerin gerisinde kalmıştır. Trismusta TabM ve DANets tüm hastalara birbirine çok yakın risk vermiş (fiilen öğrenememiş), bu nedenle tüm hastaları \"trismus var\" olarak sınıflandırmıştır (doğruluk %17, duyarlılık %100). Bu modeller binlerce örnek içeren veri setleri için tasarlanmıştır; 88 hasta ve 15 trismus vakası bu modellerin öğrenmesi için yetersizdir. Sonuçlar elde edildiği şekliyle raporlanmış, sonuca bakılarak ayar değiştirilmemiştir."));

// Yatay bölüm: ayrıntılı ölçütler
const sectionPortrait1 = ch.splice(0);
const land = [];
land.push(H2("5.7 Tüm başarı ölçütleri"));
land.push(P("Aşağıdaki tablolarda her model için tüm başarı ölçütleri 10 tekrarın ortalaması olarak verilmiştir (güven aralıkları ekteki Excel dosyasındadır: 04_tum_modeller_ozet.xlsx). Eşiğe bağlı ölçütler 0.5 eşiğiyle hesaplanmıştır."));
const mcols = ["Model", "Set", "Doğruluk", "Dengeli doğr.", "Kesinlik", "Duyarlılık", "Özgüllük", "F1", "ROC-AUC", "PR-AUC", "Brier"];
const mw = [2770, 1000, 1200, 1200, 1200, 1200, 1200, 1100, 1200, 1200, 1100];
let tno = 7;
for (const oc of ["siddetli_agri", "gec_agri", "trismus"]) {
  const rows = [];
  for (const fs of ["A_ameliyat_oncesi", "B_tum_degiskenler"]) for (const m of D.order) {
    const v = D.metrics[`${oc}|${fs}|${m}`]; if (v) rows.push([m, FS[fs], ...v]);
  }
  land.push(table(mcols, rows, mw, { size: 15, numFrom: 2, rowStyle: r => r[1] === "Model B" ? { fill: "F3F6FA" } : {} }));
  land.push(Cap(`Tablo 5.${tno++}. ${OC[oc]}: tüm modellerin başarı ölçütleri (n = 88).`));
}
land.push(P("Doğruluk sütunu tek başına yorumlanmamalıdır: referans model şiddetli ağrıda 0.59, trismusta 0.83 doğruluk alır, ancak özgüllüğü (ağrıda) veya duyarlılığı (trismusta) sıfırdır."));

// 5.8 Risk faktörleri
const rest = [];
rest.push(H2("5.8 Risk faktörlerinin önem dereceleri"));
rest.push(P("Önem analizi şiddetli ağrı ve trismus için yapılmıştır; 3. gün ağrısında hiçbir model şanstan iyi olmadığından önem analizi anlamlı değildir. Tablo 5.10, öğrenebilen modellerin (lojistik regresyon, rastgele orman, XGBoost) permütasyon önemine göre ortak sıralamasını verir. Trismus Model B'de lojistik regresyon ve XGBoost çapraz doğrulamada hiçbir değişken kullanmamış (herkese aynı risk) ve ortak sıralamanın dışında tutulmuştur."));
const uz = D.uzlasi;
const uzRows = [];
for (const [oc, fs] of [["siddetli_agri", "A_ameliyat_oncesi"], ["siddetli_agri", "B_tum_degiskenler"], ["trismus", "A_ameliyat_oncesi"]]) {
  uz.filter(r => r[0] === oc && r[1] === fs).slice(0, 6).forEach(r =>
    uzRows.push([OC[oc], FS[fs], r[2], r[3], `%${r[4]}`, `${r[5]} / ${r[6]}`]));
}
rest.push(table(["Sonuç", "Set", "Değişken", "Ortalama sıra", "İlk 3'te olma", "Olumlu katkı veren model"], uzRows,
  [1600, 1100, 2600, 1300, 1400, 1638], { size: 16, numFrom: 3 }));
rest.push(Cap("Tablo 5.10. Permütasyon önemine göre ilk 6 risk faktörü (3 modelin ortak sıralaması, 50 bölme). \"İlk 3'te olma\": değişkenin bölmelerde ilk 3 arasında yer alma yüzdesi (kararlılık)."));
rest.push(P("**Şiddetli ağrı:**"));
rest.push(B("**Anatomik komşuluk** üç modelin üçünde de birinci sıradadır ve bölmelerin %87'sinde (Model A) ilk 3'te yer alır. Komşuluk arttıkça (kanal/sinüse yaklaştıkça) şiddetli ağrı riski artar."));
rest.push(B("Lojistik regresyonda anatomik komşuluğun 1 standart sapma artışı için odds oranı 1.44'tür. Modelin ayar seçimi güçlü sadeleştirmeyi tercih etmiş ve anatomik komşuluk dışında (Model B'de çok küçük katkıyla irrigasyon hariç) tüm değişkenlerin katsayısını sıfırlamıştır."));
rest.push(B("Ameliyat değişkenleri eklendiğinde (Model B) **operasyon süresi** ikinci sıraya çıkar (üç modelde de olumlu katkı); ardından irrigasyon miktarı gelir. Bu iki değişken büyük olasılıkla operasyonun zorluğunu yansıtmaktadır."));
rest.push(B("Kök morfolojisi ve BMI bazı modellerde katkı verir ancak kararsızdır. Yaş, cinsiyet, sigara, Winter, Pell-Gregory, oral hijyen ve flep tasarımının bu veride tahmine katkısı yoktur."));
rest.push(P("**Trismus (Model A):**"));
rest.push(B("Anatomik komşuluk birinci sıradadır (üç modelde de olumlu katkı); ardından BMI ve yaş gelir."));
rest.push(B("SHAP grafiğine göre yüksek anatomik komşuluk, ileri yaş, kadın cinsiyet ve sistemik hastalık riski artırmakta; düşük BMI riski artırmaktadır."));
rest.push(B("Sigara riski azaltıyor görünmektedir. Bu klinik olarak beklenmeyen bir sonuçtur ve küçük örneklemden kaynaklanan tesadüfi bir bulgu olarak değerlendirilmelidir."));
rest.push(table(["Sonuç", "Set", "Değişken", "Katsayı", "Odds oranı"],
  D.or.map(r => [OC[r[0]], FS[r[1]], r[2].replace(/_/g, " "), r[3], r[4]]), [1900, 1300, 3000, 1600, 1838], { size: 17, numFrom: 3 }));
rest.push(Cap("Tablo 5.11. Lojistik regresyonda sıfırdan farklı katsayılar (tüm veri, en sık seçilen ayarlar). Odds oranı 1 standart sapma artış için verilmiştir."));

const permFigs = [];
permFigs.push(img("onem_siddetli_agri.png", 940, 608));
permFigs.push(Cap("Şekil 5.4. Şiddetli ağrı: permütasyon önemi (AUC'deki ortalama düşüş ± standart hata). Üst sıra Model A, alt sıra Model B. Gri çubuklar katkısı olmayan değişkenlerdir."));
permFigs.push(new Paragraph({ children: [new PageBreak()] }));
permFigs.push(img("onem_trismus.png", 940, 608));
permFigs.push(Cap("Şekil 5.5. Trismus: permütasyon önemi. Model B'de lojistik regresyon ve XGBoost hiçbir değişken kullanmamıştır."));

const shapPart = [];
shapPart.push(img("shap_siddetli_agri_A_ameliyat_oncesi_XGBoost.png", 480, 360));
shapPart.push(Cap("Şekil 5.6. Şiddetli ağrı, XGBoost (Model A): SHAP grafiği. Her nokta bir hastadır; sağa doğru noktalar riski artırır. Renk değişkenin değerini gösterir (kırmızı = yüksek, mavi = düşük)."));
shapPart.push(img("shap_trismus_A_ameliyat_oncesi_XGBoost.png", 480, 360));
shapPart.push(Cap("Şekil 5.7. Trismus, XGBoost (Model A): SHAP grafiği."));

// 6. Tartışma
const disc = [];
disc.push(BR());
disc.push(H1("6. Değerlendirme ve Tartışma"));
disc.push(H2("6.1 Ana bulguların yorumu"));
disc.push(P("Bu pilot analizde, 88 hastalık veride klinik kullanım için yeterli tahmin gücüne sahip bir model elde edilememiştir. Klinik karar destek amacıyla genellikle en az 0.70–0.75 ROC-AUC beklenirken, en iyi modeller 0.60 civarında kalmıştır. Bu sonuç bir yöntem hatası değil, örneklem büyüklüğünün doğal sonucudur ve literatürle uyumludur: küçük veri setlerinde basit, cezalandırmalı lojistik regresyon çoğu zaman karmaşık modeller kadar veya onlardan daha iyi performans gösterir. Derin tablo modellerinin en zayıf grup olması da bu durumu desteklemektedir."));
disc.push(P("Çalışmanın en sağlam bulgusu **anatomik komşuluğun** şiddetli postoperatif ağrı ile tutarlı ilişkisidir. Bu ilişki birbirinden bağımsız üç yaklaşımda (tek değişkenli test, cezalandırmalı lojistik regresyon ve çok modelli önem analizi) aynı yönde ve birinci sırada ortaya çıkmıştır. Kökün mandibular kanal veya maksiller sinüs ile yakın ilişkisinin daha zor ve travmatik bir cerrahiye işaret etmesi klinik olarak açıklanabilir bir bulgudur."));
disc.push(P("Operasyon süresi ve irrigasyon miktarının ağrı ile ilişkisi, cerrahi zorluğun bir göstergesi olarak yorumlanabilir; ancak bunlar operasyon sırasında ortaya çıkan değişkenlerdir ve operasyon öncesi karar destek amacıyla kullanılamaz."));
disc.push(H2("6.2 Sınırlılıklar"));
disc.push(B("**Küçük örneklem:** 88 hasta ve trismus için 15 vaka, tahmin modelleri için yetersizdir. Riley ve arkadaşlarının örneklem büyüklüğü ölçütlerine göre 10–15 değişkenli güvenilir bir model için ağrıda yaklaşık 700–1000, trismusta 1000'in üzerinde hasta gerekmektedir."));
disc.push(B("**Seçilim yanlılığı riski:** Takibi eksik kayıtların büyük kısmı maksiller dişlerdir; sonuçlar ağırlıklı olarak mandibular dişleri temsil etmektedir."));
disc.push(B("**Nadir komplikasyonlar:** Alveolit, enfeksiyon, parestezi ve sinüs komplikasyonu modellenememiştir."));
disc.push(B("**Tek merkez ve dış doğrulama eksikliği:** Modeller yalnızca iç çapraz doğrulama ile değerlendirilmiştir."));
disc.push(B("**Hekim tecrübesi** değişkeni neredeyse tek gruptan oluştuğu için değerlendirilememiştir."));
disc.push(B("**Çoklu karşılaştırma:** Çok sayıda model ve sonuç test edildiğinden sınırda anlamlı sonuçlar tesadüfi olabilir."));
disc.push(B("**VAS eşiği:** Ana sonuç (herhangi bir gün VAS ≥ 7) önceden belirlenmiş bir eşiğe dayanır; farklı eşikler farklı sonuç verebilir."));
disc.push(H2("6.3 Öneriler ve sonraki adımlar"));
disc.push(N2("Takibi eksik 57 kaydın (özellikle maksiller dişlerin) tamamlanması."));
disc.push(N2("Veri toplamaya devam edilmesi; mümkünse çok merkezli bir yapıya geçilmesi. 200–300 hasta bile sonuçları belirgin şekilde güçlendirecektir."));
disc.push(N2("Veri toplama sürerse sonradan eklenen hastaların zamansal dış doğrulama seti olarak kullanılması."));
disc.push(N2("Hekim tecrübesi değişkeninde gruplar arası dengenin sağlanması."));
disc.push(N2("Karar destek uygulamasının (yalnızca ameliyat öncesi değişkenlerle, Model A) araştırma prototipi olarak geliştirilmesi; yeterli tahmin gücüne ulaşılana kadar \"klinik kullanım için uygun değildir\" uyarısıyla sunulması."));
disc.push(N2("Raporlamada tahmin modeli çalışmaları için standart olan TRIPOD+AI kontrol listesinin kullanılması."));
disc.push(H2("6.4 Sonuç"));
disc.push(P("Pilot veride, lineer, lineer olmayan, topluluk ve derin tablo yöntemlerinden oluşan 10 modelin hiçbiri gömülü 20 yaş dişi çekimi sonrası komplikasyonları klinik kullanım için yeterli doğrulukla tahmin edememiştir. Basit lojistik regresyon karmaşık yöntemler kadar başarılıdır; derin tablo modelleri bu örneklem büyüklüğünde klasik yöntemlerin gerisinde kalmıştır. Anatomik komşuluk, postoperatif şiddetli ağrı için tutarlı tek risk faktörüdür. Klinik karar destek aracı geliştirilebilmesi için daha büyük ve dış doğrulamalı bir örneklem gereklidir."));

// Ekler
const ek = [];
ek.push(BR());
ek.push(H1("Ekler"));
ek.push(H2("Ek-1. Tek değişkenli analizler: 3. gün ağrısı ve trismus"));
for (const [k, nm, no] of [["gec_agri", "3. gün ağrısı (VAS ≥ 4)", "E1.1"], ["trismus", "Trismus", "E1.2"]]) {
  const t = D["t2_" + k];
  ek.push(table(["Değişken", "Kategori", "Toplam", "Yok", "Var", "p", "Test", "Eksik"],
    t.rows.map(r => r.slice(0, 8)), [2300, 1900, 1050, 1050, 1050, 650, 1088, 550],
    { size: 15, numFrom: 2, rowStyle: r => (r[0] && r[0] !== "n") ? { bold: true, fill: "EDF2F9" } : {} }));
  ek.push(Cap(`Tablo ${no}. ${nm} olan ve olmayan hastaların karşılaştırması (n = 88).`));
}
ek.push(H2("Ek-2. Veri kalitesi kontrol listesi"));
ek.push(table(["Excel satırı", "Hasta kodu", "Konu"], D.kontrol, [1400, 1300, 6938], { size: 16 }));
ek.push(Cap("Tablo E2.1. Veri temizleme sırasında işaretlenen ve araştırmacı tarafından kontrol edilmesi gereken noktalar. \"ÇÖZÜLDÜ\" ile başlayanlar araştırmacı onayıyla düzeltilmiştir."));
ek.push(H2("Ek-3. Analiz dosyaları"));
ek.push(P("Bu raporda özetlenen tüm sonuçların ayrıntıları aşağıdaki dosyalardadır:"));
ek.push(table(["Dosya", "İçerik"], [
  ["AYBERK_TEZ_temiz_anonim.xlsx", "Temiz, anonimleştirilmiş veri; değişken kodlaması; değişiklik günlüğü; kontrol listesi"],
  ["01_tanimlayici_tablolar.xlsx", "Tablo 1, sonuçlara göre tek değişkenli karşılaştırmalar, günlük VAS"],
  ["04_tum_modeller_ozet.xlsx", "11 modelin tüm başarı ölçütleri ve %95 güven aralıkları"],
  ["03_karsilastirma.xlsx", "AUC, şansa karşı test, lojistik regresyonla karşılaştırma"],
  ["02_sonuclar_*.xlsx", "Model bazında tekrar sonuçları ve seçilen ayarlar"],
  ["05_risk_faktorleri.xlsx", "Permütasyon önemi, kararlılık, SHAP özetleri"],
  ["sekiller/", "AUC, ROC, kalibrasyon, permütasyon önemi ve SHAP grafikleri"],
], [3500, 6138], { size: 16 }));
ek.push(P("Analiz kodu Python (scikit-learn, XGBoost, pytabkit, pytorch-tabular, SHAP) ile yazılmıştır ve tüm sonuçlar sabit rastgelelik tohumuyla tekrarlanabilir."));

// ---------- belge ----------
const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
  children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, font: FONT, color: "666666" })] })] });
const pagePortrait = { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } };
const pageLandscape = { size: { width: 11906, height: 16838, orientation: PageOrientation.LANDSCAPE }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } };

const doc = new Document({
  creator: "Tez çalışması", title: "Gömülü 20 yaş dişi çekimi sonrası komplikasyon riski – Bulgular raporu",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 32, bold: true, color: BLUE }, paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true, color: BLUE }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 23, bold: true }, paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [
    { reference: "madde", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
    { reference: "sayi", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
  ] },
  features: { updateFields: true },
  sections: [
    { properties: { page: pagePortrait }, footers: { default: footer }, children: sectionPortrait1 },
    { properties: { page: pageLandscape }, footers: { default: footer }, children: [...land, new Paragraph({ children: [new PageBreak()] }), ...rest, new Paragraph({ children: [new PageBreak()] }), ...permFigs] },
    { properties: { page: pagePortrait }, footers: { default: footer }, children: [...shapPart, ...disc, ...ek] },
  ],
});

Packer.toBuffer(doc).then(buf => { fs.writeFileSync(OUT, buf); console.log("yazıldı:", OUT); });
