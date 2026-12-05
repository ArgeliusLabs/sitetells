"""
Signature database for sitetells.

Everything the analyzer "knows" lives here so it can be extended without
touching the analysis code. Pull requests that add signatures are the
easiest way to make this tool better.

Region keys
-----------
zh-Hans  Simplified Chinese (mainland China / PRC)
zh-Hant  Traditional Chinese (Taiwan / Hong Kong / Macau)
ja       Japanese
ko       Korean
ru       Russian / Russian-speaking environment
uk       Ukrainian
fa       Persian (Iran)
ar       Arabic
ur       Urdu
he       Hebrew
th       Thai
my       Burmese
vi       Vietnamese
tr       Turkish

Weights
-------
1-3   weak / circumstantial
4-6   medium
7-10  strong
"""

REGION_LABELS = {
    "zh-Hans": "Simplified Chinese (mainland China / PRC)",
    "zh-Hant": "Traditional Chinese (Taiwan / Hong Kong)",
    "ja": "Japanese",
    "ko": "Korean",
    "ru": "Russian / Russian-speaking",
    "uk": "Ukrainian",
    "fa": "Persian (Iran)",
    "ar": "Arabic",
    "ur": "Urdu",
    "he": "Hebrew",
    "th": "Thai",
    "my": "Burmese",
    "vi": "Vietnamese",
    "tr": "Turkish",
    "hi": "Hindi",
    "en": "English",
}

# Map an html lang / locale code to a region key.
LANG_TO_REGION = {
    "zh": "zh-Hans", "zh-cn": "zh-Hans", "zh-hans": "zh-Hans", "zh-sg": "zh-Hans",
    "zh_cn": "zh-Hans", "zh-hans-cn": "zh-Hans", "cn": "zh-Hans",
    "zh-tw": "zh-Hant", "zh-hk": "zh-Hant", "zh-hant": "zh-Hant", "zh-mo": "zh-Hant",
    "zh_tw": "zh-Hant", "zh-hant-tw": "zh-Hant",
    "ja": "ja", "ja-jp": "ja", "ko": "ko", "ko-kr": "ko",
    "ru": "ru", "ru-ru": "ru", "uk": "uk", "uk-ua": "uk", "be": "ru",
    "fa": "fa", "fa-ir": "fa", "ar": "ar", "ur": "ur", "he": "he", "iw": "he",
    "th": "th", "my": "my", "vi": "vi", "tr": "tr",
    "en": "en", "en-us": "en", "en-gb": "en", "en-au": "en", "en-ca": "en",
}

# ---------------------------------------------------------------------------
# Fonts
# ---------------------------------------------------------------------------
# name (lowercase, no quotes) -> region
# "kind" lets the report explain what the font is.
FONTS = {}


def _add_fonts(region, kind, names):
    for n in names:
        FONTS[n.lower()] = (region, kind)


_add_fonts("zh-Hans", "Simplified Chinese web/UI font", [
    "Noto Sans SC", "Noto Serif SC", "Noto Sans CJK SC", "Noto Serif CJK SC",
    "Noto Sans Simplified Chinese", "Source Han Sans SC", "Source Han Sans CN",
    "Source Han Serif SC", "Source Han Serif CN", "Source Han Sans",
    "PingFang SC", "Hiragino Sans GB", "Heiti SC", "STHeiti", "STHeiti Light",
    "STXihei", "STSong", "STKaiti", "STFangsong", "Songti SC", "Kaiti SC",
    "Microsoft YaHei", "Microsoft YaHei UI", "MicrosoftYaHei", "YaHei",
    "SimSun", "SimHei", "NSimSun", "KaiTi", "KaiTi_GB2312", "FangSong",
    "FangSong_GB2312", "DengXian", "WenQuanYi Micro Hei", "WenQuanYi Zen Hei",
    "WenQuanYi Micro Hei Mono", "Droid Sans Fallback", "HarmonyOS Sans SC",
    "HarmonyOS_Regular", "MiSans", "Alibaba PuHuiTi", "AlibabaPuHuiTi",
    "Alibaba Sans", "OPPOSans", "vivo Sans", "ZCOOL XiaoWei",
    "ZCOOL QingKe HuangYou", "Ma Shan Zheng", "Zhi Mang Xing", "LXGW WenKai",
    "Smiley Sans", "Douyin Sans", "TencentSans", "HYQiHei", "FZLanTingHei",
    "FZLanTingHeiS-R-GB", "Lantinghei SC", "Yuanti SC", "Baoli SC",
    "Hannotate SC", "HanziPen SC", "Wawati SC", "Weibei SC", "Xingkai SC",
    "Yuppy SC", "LiSu", "YouYuan", "STZhongsong", "STCaiyun", "STHupo",
    "STLiti", "STXingkai", "STXinwei",
    # Chinese-character names, as Chinese developers often write them
    "微软雅黑", "宋体", "文泉驿正黑", "文泉驿微米黑", "新宋体", "黑体", "楷体", "仿宋", "等线", "苹方",
    "苹方-简", "华文黑体", "华文细黑", "华文宋体", "华文楷体", "思源黑体",
    "思源宋体", "冬青黑体", "幼圆", "隶书", "方正兰亭黑", "阿里巴巴普惠体",
])

_add_fonts("zh-Hant", "Traditional Chinese web/UI font", [
    "Noto Sans TC", "Noto Serif TC", "Noto Sans HK", "Noto Serif HK",
    "Noto Sans CJK TC", "Noto Sans CJK HK", "Source Han Sans TC",
    "Source Han Sans TW", "Source Han Sans HK", "Source Han Serif TC",
    "PingFang TC", "PingFang HK", "Heiti TC", "LiHei Pro", "LiSong Pro",
    "Microsoft JhengHei", "Microsoft JhengHei UI", "PMingLiU", "MingLiU",
    "MingLiU_HKSCS", "PMingLiU-ExtB", "DFKai-SB", "BiauKai", "Songti TC",
    "Kaiti TC", "Hiragino Sans CNS", "Apple LiGothic", "Apple LiSung",
    "jf-openhuninn", "GenSenRounded",
    "微軟正黑體", "新細明體", "文泉驛正黑", "文泉驛微米黑", "細明體", "標楷體", "蘋方", "儷黑 Pro",
    "思源黑體", "源樣黑體",
])

_add_fonts("ja", "Japanese web/UI font", [
    "Noto Sans JP", "Noto Serif JP", "Noto Sans CJK JP", "Source Han Sans JP",
    "Source Han Sans J", "Hiragino Kaku Gothic Pro", "Hiragino Kaku Gothic ProN",
    "Hiragino Sans", "Hiragino Mincho Pro", "Hiragino Mincho ProN",
    "Hiragino Maru Gothic Pro", "Meiryo", "Meiryo UI", "Yu Gothic", "YuGothic",
    "Yu Gothic UI", "Yu Mincho", "YuMincho", "MS Gothic", "MS PGothic",
    "MS UI Gothic", "MS Mincho", "MS PMincho", "Osaka", "IPAexGothic",
    "IPAGothic", "IPAexMincho", "M PLUS 1p", "M PLUS Rounded 1c",
    "Kosugi", "Kosugi Maru", "Sawarabi Gothic", "Sawarabi Mincho",
    "Zen Kaku Gothic New", "Zen Maru Gothic", "BIZ UDPGothic", "BIZ UDGothic",
    "Kiwi Maru", "Shippori Mincho", "Dela Gothic One", "Murecho",
    "メイリオ", "ヒラギノ角ゴ Pro W3", "ヒラギノ角ゴ ProN W3",
    "ヒラギノ角ゴシック", "游ゴシック", "游明朝", "ＭＳ Ｐゴシック",
    "ＭＳ ゴシック", "ＭＳ 明朝",
])

_add_fonts("ko", "Korean web/UI font", [
    "Noto Sans KR", "Noto Serif KR", "Noto Sans CJK KR", "Source Han Sans K",
    "Source Han Sans KR", "Malgun Gothic", "Apple SD Gothic Neo",
    "AppleSDGothicNeo", "Nanum Gothic", "NanumGothic", "Nanum Myeongjo",
    "NanumMyeongjo", "NanumSquare", "Nanum Barun Gothic", "NanumBarunGothic",
    "Dotum", "Gulim", "Batang", "Gungsuh", "Pretendard", "Pretendard Variable",
    "Spoqa Han Sans", "Spoqa Han Sans Neo", "SUIT", "Gmarket Sans",
    "Black Han Sans", "Do Hyeon", "Jua", "Gowun Dodum", "IBM Plex Sans KR",
    "맑은 고딕", "나눔고딕", "돋움", "굴림", "바탕", "애플 SD 산돌고딕 Neo",
])

# Cyrillic-market fonts. These are made by Russian foundries or are
# overwhelmingly used on Russian-language sites. Weaker than CJK fonts,
# because plenty of Western designers use some of them too.
_add_fonts("ru", "font from a Russian foundry / Russian-market font", [
    "PT Sans", "PT Serif", "PT Mono", "PT Sans Caption", "PT Sans Narrow",
    "PT Root UI", "PT Astra Sans", "PT Astra Serif", "Golos", "Golos Text",
    "Golos UI", "YS Text", "YS Display", "Yandex Sans", "Yandex Sans Text",
    "Yandex Sans Display", "Circe", "Gilroy", "TT Norms", "TT Norms Pro",
    "TT Commons", "TT Hoves", "TT Firs Neue", "Museo Sans Cyrl",
    "Futura PT", "Proxima Nova Cyrillic", "Helios", "Pragmatica",
    "Geometria", "Stem", "Formular", "Graphik LC", "Akrobat", "Bebas Neue Cyrillic",
    "VK Sans", "VK Sans Display", "VK Sans Text",
])

_add_fonts("fa", "Persian (Farsi) web font", [
    "Vazir", "Vazirmatn", "Vazir FD", "IRANSans", "IRANSansX", "IRANSansWeb",
    "IRANSans FaNum", "IRANYekan", "IRANYekanX", "Yekan", "Yekan Bakh",
    "Shabnam", "Sahel", "Samim", "Tanha", "Parastoo", "Gandom", "Nahid",
    "Mitra", "Nazanin", "B Nazanin", "B Mitra", "B Yekan", "B Titr",
    "Estedad", "Dana", "Peyda", "Kalameh", "Lalezar", "Morabba", "Anjoman",
    "Shabnam FD", "Sahel FD",
])

_add_fonts("ar", "Arabic web font", [
    "Noto Kufi Arabic", "Noto Naskh Arabic", "Noto Sans Arabic", "Tajawal",
    "Cairo", "Almarai", "Amiri", "Changa", "El Messiri", "Harmattan",
    "Lateef", "Mada", "Markazi Text", "Reem Kufi", "Scheherazade New",
    "Droid Arabic Kufi", "Droid Arabic Naskh", "GE SS Two", "Dubai",
    "Traditional Arabic", "Simplified Arabic", "Arabic Typesetting",
    "Sakkal Majalla", "IBM Plex Sans Arabic", "Readex Pro", "Alexandria",
])

_add_fonts("ur", "Urdu web font", [
    "Noto Nastaliq Urdu", "Jameel Noori Nastaleeq", "Alvi Nastaleeq",
    "Mehr Nastaliq", "Gulzar",
])

_add_fonts("he", "Hebrew web font", [
    "Assistant", "Heebo", "Rubik Hebrew", "Noto Sans Hebrew", "Frank Ruhl Libre",
    "Secular One", "Varela Round Hebrew", "Arimo Hebrew", "David", "Miriam",
    "Narkisim", "Open Sans Hebrew", "Alef",
])

_add_fonts("th", "Thai web font", [
    "Noto Sans Thai", "Noto Serif Thai", "Sarabun", "Prompt", "Kanit",
    "Mitr", "Pridi", "Taviraj", "Trirong", "Chakra Petch", "IBM Plex Sans Thai",
    "Bai Jamjuree", "K2D", "Krub", "Niramit", "Thonburi", "Tahoma Thai",
    "Leelawadee", "Leelawadee UI", "Sukhumvit Set", "Anuphan",
])

_add_fonts("my", "Burmese web font", [
    "Noto Sans Myanmar", "Noto Serif Myanmar", "Padauk", "Myanmar Text",
    "Pyidaungsu", "Zawgyi-One", "Myanmar3", "Masterpiece Uni Sans",
])

_add_fonts("vi", "Vietnamese-focused web font", [
    "Be Vietnam Pro", "Be Vietnam", "Lexend Deca Vietnamese", "SVN-Gilroy",
    "Mulish Vietnamese",
])

# Regions whose fonts draw Latin text natively and are widely used outside that region
# (PT Serif, Gilroy, Be Vietnam Pro...). Putting one first says much less than putting a CJK,
# Arabic or Thai font first, so these get capped weights.
LATIN_CAPABLE_FONT_REGIONS = {"ru", "vi"}

# Individual fonts from other regions that are also popular Latin fonts on Google Fonts.
LATIN_CAPABLE_FONTS = {
    "heebo", "assistant", "frank ruhl libre", "secular one", "rubik hebrew", "open sans hebrew",
    "varela round hebrew", "arimo hebrew", "cairo", "tajawal", "almarai", "readex pro",
    "alexandria", "changa", "el messiri", "mada", "kanit", "prompt", "sarabun", "mitr",
    "chakra petch", "bai jamjuree", "k2d", "krub", "niramit", "taviraj", "trirong", "pridi",
    "anuphan", "ibm plex sans thai", "ibm plex sans arabic", "ibm plex sans kr", "m plus 1p",
    "m plus rounded 1c", "kosugi maru", "be vietnam pro",
}

# Fonts that render Latin text and are neutral. Used to decide whether a
# regional font comes first in a stack or is just a fallback.
GENERIC_FAMILIES = {
    "serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui",
    "ui-sans-serif", "ui-serif", "ui-monospace", "ui-rounded", "emoji", "math",
    "fangsong", "-apple-system", "blinkmacsystemfont", "inherit", "initial",
    "unset", "revert", "apple color emoji", "segoe ui emoji", "segoe ui symbol",
    "noto color emoji",
}

# Icon fonts: never interesting.
ICON_FONT_PATTERNS = [
    "font awesome", "fontawesome", "material icons", "material symbols",
    "glyphicons", "iconfont", "icomoon", "dashicons", "bootstrap-icons",
    "remixicon", "ionicons", "feather", "fa-", "themify", "linearicons",
    "simple-line-icons", "eicons", "elementor", "swiper-icons", "slick",
]

# ---------------------------------------------------------------------------
# Third-party hosts (scripts, styles, images, iframes, CSP allowlists)
# ---------------------------------------------------------------------------
# (suffix, region, weight, description)
HOSTS = [
    # --- China ---
    ("hm.baidu.com", "zh-Hans", 7, "Baidu Tongji analytics (China's Google Analytics)"),
    ("zz.bdstatic.com", "zh-Hans", 6, "Baidu webmaster push script"),
    ("push.zhanzhang.baidu.com", "zh-Hans", 6, "Baidu webmaster push script"),
    ("bdstatic.com", "zh-Hans", 5, "Baidu static CDN"),
    ("baidu.com", "zh-Hans", 5, "Baidu service"),
    ("bcebos.com", "zh-Hans", 6, "Baidu Cloud object storage"),
    ("baidubce.com", "zh-Hans", 6, "Baidu Cloud"),
    ("cnzz.com", "zh-Hans", 7, "CNZZ / Umeng analytics"),
    ("umeng.com", "zh-Hans", 6, "Umeng analytics (Alibaba)"),
    ("51.la", "zh-Hans", 7, "51.la analytics (Chinese)"),
    ("growingio.com", "zh-Hans", 5, "GrowingIO analytics (Chinese)"),
    ("sensorsdata.cn", "zh-Hans", 5, "Sensors Data analytics (Chinese)"),
    ("tingyun.com", "zh-Hans", 5, "Tingyun APM (Chinese)"),
    ("bootcdn.cn", "zh-Hans", 7, "BootCDN (Chinese mirror of cdnjs)"),
    ("bootcdn.net", "zh-Hans", 7, "BootCDN (Chinese mirror of cdnjs)"),
    ("bootcss.com", "zh-Hans", 7, "BootCSS CDN (Chinese)"),
    ("staticfile.org", "zh-Hans", 7, "Staticfile CDN (Chinese, Qiniu)"),
    ("staticfile.net", "zh-Hans", 7, "Staticfile CDN (Chinese, Qiniu)"),
    ("baomitu.com", "zh-Hans", 7, "360 Baomitu CDN (Chinese)"),
    ("cdnjs.loli.net", "zh-Hans", 5, "loli.net mirror (popular with Chinese devs)"),
    ("fonts.loli.net", "zh-Hans", 6, "Google Fonts mirror for mainland China"),
    ("gstatic.loli.net", "zh-Hans", 6, "Google Fonts mirror for mainland China"),
    ("fonts.googleapis.cn", "zh-Hans", 6, "Google Fonts China domain"),
    ("fonts.font.im", "zh-Hans", 6, "Google Fonts mirror for mainland China"),
    ("unpkg.zhimg.com", "zh-Hans", 7, "Zhihu npm mirror"),
    ("npm.elemecdn.com", "zh-Hans", 7, "Eleme npm mirror"),
    ("registry.npmmirror.com", "zh-Hans", 7, "npmmirror (Chinese npm mirror)"),
    ("npmmirror.com", "zh-Hans", 7, "npmmirror (Chinese npm mirror)"),
    ("alicdn.com", "zh-Hans", 6, "Alibaba CDN"),
    ("aliyuncs.com", "zh-Hans", 6, "Alibaba Cloud (OSS / services)"),
    ("aliyun.com", "zh-Hans", 5, "Alibaba Cloud"),
    ("alikunlun.com", "zh-Hans", 6, "Alibaba CDN"),
    ("kunlun", "zh-Hans", 3, "possible Alibaba CDN node name"),
    ("myqcloud.com", "zh-Hans", 6, "Tencent Cloud COS storage"),
    ("qcloud.com", "zh-Hans", 6, "Tencent Cloud"),
    ("tencent-cloud.net", "zh-Hans", 6, "Tencent Cloud"),
    ("tencent-cloud.com", "zh-Hans", 5, "Tencent Cloud"),
    ("cdn-go.cn", "zh-Hans", 6, "Tencent CDN"),
    ("gtimg.cn", "zh-Hans", 6, "Tencent static content"),
    ("gtimg.com", "zh-Hans", 6, "Tencent static content"),
    ("qpic.cn", "zh-Hans", 6, "Tencent/QQ image hosting"),
    ("qlogo.cn", "zh-Hans", 6, "QQ / WeChat avatar hosting"),
    ("res.wx.qq.com", "zh-Hans", 7, "WeChat JS-SDK"),
    ("qq.com", "zh-Hans", 5, "Tencent / QQ service"),
    ("captcha.qq.com", "zh-Hans", 7, "Tencent captcha"),
    ("turing.captcha.qcloud.com", "zh-Hans", 7, "Tencent captcha"),
    ("geetest.com", "zh-Hans", 6, "Geetest captcha (Chinese)"),
    ("weibo.com", "zh-Hans", 4, "Weibo"),
    ("sinaimg.cn", "zh-Hans", 6, "Sina/Weibo image hosting"),
    ("sinajs.cn", "zh-Hans", 6, "Sina JS"),
    ("bilibili.com", "zh-Hans", 5, "Bilibili (Chinese video platform)"),
    ("hdslb.com", "zh-Hans", 6, "Bilibili static content"),
    ("youku.com", "zh-Hans", 5, "Youku (Chinese video platform)"),
    ("iqiyi.com", "zh-Hans", 5, "iQiyi (Chinese video platform)"),
    ("ixigua.com", "zh-Hans", 5, "Xigua video (ByteDance China)"),
    ("douyin.com", "zh-Hans", 5, "Douyin (ByteDance China)"),
    ("douyinpic.com", "zh-Hans", 6, "Douyin image hosting"),
    ("bytecdntp.com", "zh-Hans", 6, "ByteDance CDN"),
    ("bytedance.com", "zh-Hans", 4, "ByteDance"),
    ("byteimg.com", "zh-Hans", 5, "ByteDance image CDN"),
    ("pstatp.com", "zh-Hans", 6, "ByteDance static CDN"),
    ("snssdk.com", "zh-Hans", 6, "ByteDance SDK"),
    ("volces.com", "zh-Hans", 6, "Volcano Engine (ByteDance cloud)"),
    ("volccdn.com", "zh-Hans", 6, "Volcano Engine CDN"),
    ("qiniucdn.com", "zh-Hans", 6, "Qiniu CDN (Chinese)"),
    ("clouddn.com", "zh-Hans", 6, "Qiniu CDN (Chinese)"),
    ("qnssl.com", "zh-Hans", 6, "Qiniu CDN (Chinese)"),
    ("qiniu.com", "zh-Hans", 5, "Qiniu cloud (Chinese)"),
    ("upaiyun.com", "zh-Hans", 6, "Upyun CDN (Chinese)"),
    ("upcdn.net", "zh-Hans", 6, "Upyun CDN (Chinese)"),
    ("huaweicloud.com", "zh-Hans", 5, "Huawei Cloud"),
    ("myhuaweicloud.com", "zh-Hans", 6, "Huawei Cloud storage"),
    ("hwcdn.net", "zh-Hans", 3, "possible Huawei CDN"),
    ("ksyun.com", "zh-Hans", 6, "Kingsoft Cloud"),
    ("ksyuncdn.com", "zh-Hans", 6, "Kingsoft Cloud CDN"),
    ("wangsu.com", "zh-Hans", 5, "Wangsu / ChinaNetCenter CDN"),
    ("chinanetcenter.com", "zh-Hans", 5, "ChinaNetCenter CDN"),
    ("360buyimg.com", "zh-Hans", 6, "JD.com image CDN"),
    ("s.360.cn", "zh-Hans", 6, "360 analytics"),
    ("360.cn", "zh-Hans", 4, "Qihoo 360"),
    ("sogou.com", "zh-Hans", 4, "Sogou"),
    ("amap.com", "zh-Hans", 6, "Amap / Gaode maps (Alibaba)"),
    ("map.baidu.com", "zh-Hans", 6, "Baidu Maps"),
    ("api.map.baidu.com", "zh-Hans", 7, "Baidu Maps API"),
    ("map.qq.com", "zh-Hans", 6, "Tencent Maps"),
    ("meiqia.com", "zh-Hans", 6, "Meiqia live chat (Chinese)"),
    ("53kf.com", "zh-Hans", 6, "53KF live chat (Chinese)"),
    ("udesk.cn", "zh-Hans", 6, "Udesk (Chinese)"),
    ("easemob.com", "zh-Hans", 6, "Easemob IM (Chinese)"),
    ("jiathis.com", "zh-Hans", 6, "JiaThis share buttons (Chinese)"),
    ("bshare.cn", "zh-Hans", 6, "bShare share buttons (Chinese)"),
    ("gitee.com", "zh-Hans", 5, "Gitee (Chinese GitHub)"),
    ("gitee.io", "zh-Hans", 5, "Gitee Pages"),
    ("coding.net", "zh-Hans", 5, "Coding.net (Tencent dev platform)"),
    ("jsdelivr.ren", "zh-Hans", 6, "jsDelivr mirror for China"),
    ("cdn.jsdmirror.com", "zh-Hans", 6, "jsDelivr mirror for China"),
    ("polyfill.alicdn.com", "zh-Hans", 6, "Alibaba polyfill service"),
    ("at.alicdn.com", "zh-Hans", 7, "Alibaba iconfont.cn icon kit"),
    ("lf3-cdn-tos.bytecdntp.com", "zh-Hans", 7, "ByteDance public library CDN"),
    ("lf6-cdn-tos.bytecdntp.com", "zh-Hans", 7, "ByteDance public library CDN"),
    ("lf9-cdn-tos.bytecdntp.com", "zh-Hans", 7, "ByteDance public library CDN"),
    ("lf26-cdn-tos.bytecdntp.com", "zh-Hans", 7, "ByteDance public library CDN"),
    ("cdn.bytedance.net", "zh-Hans", 6, "ByteDance CDN"),
    ("ip138.com", "zh-Hans", 5, "ip138 lookup (Chinese)"),
    ("pv.sohu.com", "zh-Hans", 7, "Sohu IP lookup (classic Chinese dev snippet)"),
    ("sohu.com", "zh-Hans", 4, "Sohu"),
    ("163.com", "zh-Hans", 4, "NetEase"),
    ("126.net", "zh-Hans", 5, "NetEase static content"),
    ("dun.163.com", "zh-Hans", 6, "NetEase Yidun captcha"),
    ("taobao.com", "zh-Hans", 4, "Taobao"),
    ("tmall.com", "zh-Hans", 4, "Tmall"),
    ("alipay.com", "zh-Hans", 5, "Alipay"),
    ("alipayobjects.com", "zh-Hans", 6, "Alipay static content"),
    ("weixin.qq.com", "zh-Hans", 6, "WeChat"),
    ("xiaohongshu.com", "zh-Hans", 5, "Xiaohongshu / RED"),
    ("zhihu.com", "zh-Hans", 5, "Zhihu"),
    ("zhimg.com", "zh-Hans", 6, "Zhihu static content"),
    ("toutiao.com", "zh-Hans", 5, "Toutiao (ByteDance)"),
    ("csdn.net", "zh-Hans", 5, "CSDN (Chinese dev community)"),
    ("cnblogs.com", "zh-Hans", 5, "cnblogs (Chinese dev community)"),
    ("jianshu.com", "zh-Hans", 5, "Jianshu"),
    ("juejin.cn", "zh-Hans", 5, "Juejin (Chinese dev community)"),
    ("busuanzi.ibruce.info", "zh-Hans", 7, "Busuanzi page counter (Chinese)"),
    ("valine", "zh-Hans", 2, "possible Valine comments (popular with Chinese bloggers)"),
    ("leancloud.cn", "zh-Hans", 6, "LeanCloud (Chinese BaaS)"),
    ("lncld.net", "zh-Hans", 6, "LeanCloud (Chinese BaaS)"),
    ("dcloud.net.cn", "zh-Hans", 6, "DCloud / uni-app (Chinese)"),
    ("youzan.com", "zh-Hans", 5, "Youzan (Chinese e-commerce SaaS)"),
    # --- Hong Kong / Taiwan ---
    ("hinet.net", "zh-Hant", 5, "HiNet (Chunghwa Telecom, Taiwan)"),
    ("pixnet.net", "zh-Hant", 5, "PIXNET (Taiwan)"),
    # --- Russia / Russian-speaking ---
    ("mc.yandex.ru", "ru", 7, "Yandex.Metrika analytics"),
    ("mc.yandex.com", "ru", 7, "Yandex.Metrika analytics"),
    ("mc.webvisor.org", "ru", 7, "Yandex Webvisor"),
    ("yastatic.net", "ru", 6, "Yandex static CDN"),
    ("yandex.ru", "ru", 5, "Yandex service"),
    ("yandex.net", "ru", 5, "Yandex service"),
    ("yandex.com", "ru", 4, "Yandex service"),
    ("yandexcloud.net", "ru", 6, "Yandex Cloud"),
    ("api-maps.yandex.ru", "ru", 6, "Yandex Maps API"),
    ("smartcaptcha.yandexcloud.net", "ru", 7, "Yandex SmartCaptcha"),
    ("an.yandex.ru", "ru", 6, "Yandex ad network"),
    ("top-fwz1.mail.ru", "ru", 7, "Mail.ru Top counter"),
    ("top.mail.ru", "ru", 7, "Mail.ru Top counter"),
    ("mail.ru", "ru", 5, "Mail.ru / VK"),
    ("imgsmail.ru", "ru", 6, "Mail.ru static content"),
    ("counter.yadro.ru", "ru", 7, "LiveInternet counter"),
    ("liveinternet.ru", "ru", 7, "LiveInternet counter"),
    ("counter.rambler.ru", "ru", 7, "Rambler Top100 counter"),
    ("rambler.ru", "ru", 5, "Rambler"),
    ("vk.com", "ru", 4, "VKontakte"),
    ("vk.ru", "ru", 5, "VKontakte"),
    ("userapi.com", "ru", 6, "VK static content"),
    ("vk-cdn.net", "ru", 6, "VK CDN"),
    ("vkuser.net", "ru", 6, "VK content"),
    ("ok.ru", "ru", 5, "Odnoklassniki"),
    ("mycdn.me", "ru", 6, "Odnoklassniki CDN"),
    ("jivosite.com", "ru", 6, "JivoSite live chat (Russian)"),
    ("jivo.ru", "ru", 6, "Jivo live chat (Russian)"),
    ("code.jivosite.com", "ru", 6, "JivoSite live chat (Russian)"),
    ("carrotquest.io", "ru", 5, "Carrot quest (Russian)"),
    ("calltouch.ru", "ru", 6, "Calltouch (Russian call tracking)"),
    ("roistat.com", "ru", 5, "Roistat (Russian analytics)"),
    ("bitrix24.ru", "ru", 6, "Bitrix24 (Russian CRM)"),
    ("bitrix24.com", "ru", 5, "Bitrix24 (Russian CRM)"),
    ("tildacdn.com", "ru", 5, "Tilda site builder (Russian-founded)"),
    ("tilda.ws", "ru", 5, "Tilda site builder (Russian-founded)"),
    ("tildaapi.com", "ru", 5, "Tilda site builder (Russian-founded)"),
    ("selcdn.ru", "ru", 6, "Selectel CDN"),
    ("selectel.ru", "ru", 6, "Selectel hosting"),
    ("beget.com", "ru", 5, "Beget hosting"),
    ("beget.tech", "ru", 5, "Beget hosting"),
    ("timeweb.ru", "ru", 5, "Timeweb hosting"),
    ("cloud.mail.ru", "ru", 6, "Mail.ru Cloud"),
    ("ucoz.ru", "ru", 6, "uCoz site builder (Russian)"),
    ("ucoz.net", "ru", 6, "uCoz site builder (Russian)"),
    ("nethouse.ru", "ru", 6, "Nethouse site builder (Russian)"),
    ("insales.ru", "ru", 6, "InSales e-commerce (Russian)"),
    ("rutube.ru", "ru", 5, "Rutube video"),
    ("dzen.ru", "ru", 5, "Dzen (VK)"),
    ("sber.ru", "ru", 4, "Sber"),
    ("tinkoff.ru", "ru", 4, "Tinkoff"),
    ("ddos-guard.net", "ru", 4, "DDoS-Guard (Russian-origin protection service)"),
    ("qrator.net", "ru", 5, "Qrator Labs (Russian DDoS protection)"),
    ("stormwall.pro", "ru", 5, "StormWall (Russian DDoS protection)"),
    # --- Iran ---
    ("arvancloud.ir", "fa", 7, "ArvanCloud (Iranian CDN)"),
    ("arvancloud.com", "fa", 6, "ArvanCloud (Iranian CDN)"),
    ("arvancdn.ir", "fa", 7, "ArvanCloud CDN"),
    ("arvanstorage.ir", "fa", 7, "ArvanCloud storage"),
    ("zarinpal.com", "fa", 6, "ZarinPal (Iranian payments)"),
    ("idpay.ir", "fa", 6, "IDPay (Iranian payments)"),
    ("aparat.com", "fa", 5, "Aparat (Iranian video platform)"),
    ("raychat.io", "fa", 5, "Raychat (Iranian live chat)"),
    ("goftino.com", "fa", 5, "Goftino (Iranian live chat)"),
    ("najva.com", "fa", 5, "Najva push (Iranian)"),
    ("rastikerdar", "fa", 4, "rastikerdar (Vazir / Shabnam / Sahel Persian fonts)"),
    # --- Korea ---
    ("wcs.naver.net", "ko", 6, "Naver analytics"),
    ("naver.com", "ko", 4, "Naver"),
    ("pstatic.net", "ko", 5, "Naver static content"),
    ("kakaocdn.net", "ko", 5, "Kakao CDN"),
    ("developers.kakao.com", "ko", 5, "Kakao SDK"),
    ("daumcdn.net", "ko", 5, "Daum CDN"),
    # --- Japan ---
    ("yimg.jp", "ja", 5, "Yahoo! Japan static content"),
    ("hatena.ne.jp", "ja", 4, "Hatena"),
    ("ameblo.jp", "ja", 4, "Ameba blog"),
    # --- Vietnam ---
    ("zalo.me", "vi", 5, "Zalo (Vietnamese messenger)"),
    ("zadn.vn", "vi", 5, "Zalo static content"),
]

# Top-level domains on third-party resources.
TLDS = {
    ".cn": ("zh-Hans", 4), ".com.cn": ("zh-Hans", 4), ".中国": ("zh-Hans", 4),
    ".hk": ("zh-Hant", 2), ".tw": ("zh-Hant", 3),
    ".ru": ("ru", 4), ".su": ("ru", 4), ".рф": ("ru", 4), ".by": ("ru", 3),
    ".kz": ("ru", 2),
    ".ua": ("uk", 3),
    ".ir": ("fa", 4),
    ".kp": ("ko", 6),
    ".jp": ("ja", 2), ".kr": ("ko", 2), ".vn": ("vi", 2), ".th": ("th", 2),
    ".mm": ("my", 3),
}

# ---------------------------------------------------------------------------
# HTTP response headers
# ---------------------------------------------------------------------------
# (header name, regex on value or None for presence, region, weight, note)
HEADERS = [
    ("server", r"tengine", "zh-Hans", 6, "Tengine (Alibaba's nginx fork)"),
    ("server", r"^bws", "zh-Hans", 7, "Baidu Web Server"),
    ("server", r"yunjiasu", "zh-Hans", 7, "Baidu Yunjiasu CDN"),
    ("server", r"aliyunoss", "zh-Hans", 7, "Alibaba Cloud OSS"),
    ("server", r"tencent-cos", "zh-Hans", 7, "Tencent Cloud COS"),
    ("server", r"byte-nginx|bytedance", "zh-Hans", 7, "ByteDance server"),
    ("server", r"^jsp3|^esf$", "zh-Hans", 3, "server string seen on Chinese CDNs"),
    ("server", r"openresty", "zh-Hans", 1, "OpenResty (Chinese-origin, but used worldwide)"),
    ("server", r"ddos-guard", "ru", 5, "DDoS-Guard (Russian-origin protection service)"),
    ("server", r"qrator", "ru", 6, "Qrator Labs (Russian)"),
    ("server", r"stormwall", "ru", 6, "StormWall (Russian)"),
    ("server", r"^yandex|yc-", "ru", 6, "Yandex / Yandex Cloud"),
    ("server", r"nginx-reuseport|kittenx", "ru", 5, "VK / Mail.ru server"),
    ("server", r"arvancloud", "fa", 8, "ArvanCloud (Iran)"),
    ("eagleid", None, "zh-Hans", 7, "Alibaba Cloud CDN request ID"),
    ("ali-swift-global-savetime", None, "zh-Hans", 7, "Alibaba Cloud CDN"),
    ("x-swift-savetime", None, "zh-Hans", 6, "Alibaba Cloud CDN"),
    ("x-swift-cachetime", None, "zh-Hans", 6, "Alibaba Cloud CDN"),
    ("x-oss-request-id", None, "zh-Hans", 7, "Alibaba Cloud OSS"),
    ("x-oss-server-time", None, "zh-Hans", 7, "Alibaba Cloud OSS"),
    ("x-cos-request-id", None, "zh-Hans", 7, "Tencent Cloud COS"),
    ("x-nws-log-uuid", None, "zh-Hans", 7, "Tencent Cloud CDN"),
    ("x-cache-lookup", None, "zh-Hans", 5, "Tencent Cloud CDN"),
    ("x-daa-tunnel", None, "zh-Hans", 5, "Tencent CDN"),
    ("x-tt-logid", None, "zh-Hans", 6, "ByteDance infrastructure"),
    ("x-tt-trace-id", None, "zh-Hans", 6, "ByteDance infrastructure"),
    ("x-bce-request-id", None, "zh-Hans", 7, "Baidu Cloud"),
    ("x-qiniu-zone", None, "zh-Hans", 7, "Qiniu cloud"),
    ("x-upyun-request-id", None, "zh-Hans", 7, "Upyun CDN"),
    ("x-hcs-proxy-type", None, "zh-Hans", 6, "Huawei Cloud CDN"),
    ("x-powered-by", r"thinkphp", "zh-Hans", 7, "ThinkPHP (Chinese PHP framework)"),
    ("x-powered-by", r"bitrix", "ru", 7, "1C-Bitrix (Russian CMS)"),
    ("x-powered-cms", r"bitrix", "ru", 7, "1C-Bitrix (Russian CMS)"),
    ("x-bitrix-composite", None, "ru", 7, "1C-Bitrix (Russian CMS)"),
    ("x-yandex-req-id", None, "ru", 6, "Yandex infrastructure"),
    ("x-ddos-protection", r"ddos-guard", "ru", 4, "DDoS-Guard"),
    ("ar-poweredby", None, "fa", 8, "ArvanCloud (Iran)"),
    ("ar-cache", None, "fa", 8, "ArvanCloud (Iran)"),
    ("ar-sid", None, "fa", 8, "ArvanCloud (Iran)"),
]

# ---------------------------------------------------------------------------
# CMS / frameworks / UI kits (matched against HTML, script/link URLs, headers)
# ---------------------------------------------------------------------------
# (regex, region, weight, tier, note)
# tier "build" = says something about who built it
FRAMEWORKS = [
    (r"/dede/|\bdedecms\b|\bdedeajax\b", "zh-Hans", 8, "build", "DedeCMS (Chinese CMS)"),
    (r"\bdiscuz\b|forum\.php\?mod=", "zh-Hans", 7, "build", "Discuz! forum (Chinese)"),
    (r"\bphpcms\b", "zh-Hans", 8, "build", "PHPCMS (Chinese CMS)"),
    (r"\bempirecms\b|/e/data/|/e/extend/", "zh-Hans", 7, "build", "EmpireCMS (Chinese)"),
    (r"\becshop\b", "zh-Hans", 7, "build", "ECShop (Chinese e-commerce)"),
    (r"\bthinkphp\b|\bthink_template\b", "zh-Hans", 6, "build", "ThinkPHP (Chinese PHP framework)"),
    (r"\bpbootcms\b", "zh-Hans", 8, "build", "PbootCMS (Chinese)"),
    (r"\bmetinfo\b", "zh-Hans", 8, "build", "MetInfo (Chinese CMS)"),
    (r"\bzblog\b|/zb_system/|/zb_users/", "zh-Hans", 7, "build", "Z-BlogPHP (Chinese)"),
    (r"\btypecho\b", "zh-Hans", 4, "build", "Typecho (Chinese-developed blog engine, used abroad too)"),
    (r"\bfastadmin\b", "zh-Hans", 7, "build", "FastAdmin (Chinese admin framework)"),
    (r"\bruoyi\b", "zh-Hans", 7, "build", "RuoYi (Chinese admin framework)"),
    (r"\bjeecg\b", "zh-Hans", 7, "build", "JeecgBoot (Chinese low-code)"),
    (r"\blayui\b", "zh-Hans", 6, "build", "Layui (UI kit used almost only by Chinese devs)"),
    (r"\buni-app\b|\buniapp\b|dcloud\.net\.cn|\bdcloudio\b", "zh-Hans", 6, "build", "uni-app (Chinese cross-platform framework)"),
    (r"\bvant\b|vant\.min|/vant@", "zh-Hans", 4, "build", "Vant UI (Youzan)"),
    (r"element-ui|element-plus|\bel-button\b|\bel-dialog\b", "zh-Hans", 3, "build", "Element UI (Eleme; common in China, used abroad)"),
    (r"\biview\b|\bview-design\b|\bivu-[a-z]", "zh-Hans", 4, "build", "iView / ViewDesign (Chinese UI kit)"),
    (r"\barco-design\b|\barco-btn\b", "zh-Hans", 4, "build", "Arco Design (ByteDance)"),
    (r"tdesign|\bt-button\b", "zh-Hans", 4, "build", "TDesign (Tencent)"),
    (r"\bantd\b|ant-design|ant-btn", "zh-Hans", 1, "build", "Ant Design (Alibaba; used worldwide, weak)"),
    (r"\bumijs\b|/umi\.[0-9a-f]*\.?js|\b__umi\b", "zh-Hans", 4, "build", "UmiJS (Alibaba)"),
    (r"\bamis\.(min\.)?js\b|baidu/amis", "zh-Hans", 5, "build", "amis (Baidu low-code)"),
    (r"\bhalo-theme\b|/themes/halo/|\bhalo\.run\b", "zh-Hans", 5, "build", "Halo blog (Chinese)"),
    (r"wordpress.*wp-china-yes|wp-china-yes", "zh-Hans", 8, "build", "WP-China-Yes plugin (WordPress for mainland China)"),
    (r"/bitrix/|\bbx-panel\b|\bBX\.message\b|\bbitrix_sessid\b", "ru", 8, "build", "1C-Bitrix (Russian CMS)"),
    (r"\btildacdn\b|\bt-records\b|\btilda-[a-z]", "ru", 5, "build", "Tilda site builder (Russian-founded)"),
    (r"datalife engine|\bvar dle_root\b|/engine/classes/", "ru", 7, "build", "DataLife Engine (Russian CMS)"),
    (r"\binstantcms\b", "ru", 7, "build", "InstantCMS (Russian)"),
    (r"\bumi\.cms\b|\bumi-cms\b", "ru", 7, "build", "UMI.CMS (Russian)"),
    (r"/netcat/|netcat_", "ru", 4, "build", "NetCat CMS (Russian)"),
    (r"\bucoz\.(ru|net|com|ua|org|kz)\b|//s\d+\.ucoz\.|/\.s/src/", "ru", 6, "build", "uCoz (Russian site builder)"),
    (r"\bcs-cart\b", "ru", 2, "build", "CS-Cart (Russian-developed e-commerce)"),
    (r"\bmodx\b", "ru", 1, "build", "MODX (big Russian community, used worldwide)"),
    (r"\bocstore\b", "ru", 6, "build", "ocStore (Russian OpenCart fork)"),
]

# ---------------------------------------------------------------------------
# <meta> tags
# ---------------------------------------------------------------------------
# (name or http-equiv, value regex or None, region, weight, tier, note)
META = [
    ("baidu-site-verification", None, "zh-Hans", 6, "infra", "verified with Baidu Webmaster Tools"),
    ("360-site-verification", None, "zh-Hans", 7, "infra", "verified with 360 Search"),
    ("sogou_site_verification", None, "zh-Hans", 7, "infra", "verified with Sogou"),
    ("shenma-site-verification", None, "zh-Hans", 7, "infra", "verified with Shenma (UC/Alibaba search)"),
    ("bytedance-verification-code", None, "zh-Hans", 7, "infra", "verified with ByteDance search"),
    ("applicable-device", None, "zh-Hans", 7, "build", "Baidu mobile-adaptation meta tag (Chinese SEO habit)"),
    ("mobile-agent", None, "zh-Hans", 6, "build", "Baidu mobile-agent meta tag"),
    ("renderer", r"webkit", "zh-Hans", 8, "build", "tells Chinese dual-engine browsers (360/QQ/Sogou) to use WebKit; a near-universal Chinese template line"),
    ("force-rendering", r"webkit", "zh-Hans", 8, "build", "Chinese dual-engine browser hint"),
    ("x5-orientation", None, "zh-Hans", 7, "build", "Tencent X5 browser (QQ/WeChat) hint"),
    ("x5-fullscreen", None, "zh-Hans", 7, "build", "Tencent X5 browser (QQ/WeChat) hint"),
    ("x5-page-mode", None, "zh-Hans", 7, "build", "Tencent X5 browser (QQ/WeChat) hint"),
    ("screen-orientation", None, "zh-Hans", 6, "build", "UC Browser hint"),
    ("full-screen", None, "zh-Hans", 6, "build", "UC Browser hint"),
    ("browsermode", None, "zh-Hans", 6, "build", "UC Browser hint"),
    ("imagemode", None, "zh-Hans", 6, "build", "UC Browser hint"),
    ("nightmode", None, "zh-Hans", 6, "build", "UC Browser hint"),
    ("layoutmode", None, "zh-Hans", 6, "build", "UC Browser hint"),
    ("wap-font-scale", None, "zh-Hans", 6, "build", "UC/Chinese mobile browser hint"),
    ("yandex-verification", None, "ru", 5, "infra", "verified with Yandex Webmaster"),
    ("mailru-domain", None, "ru", 6, "infra", "Mail.ru domain verification"),
    ("mailru-verification", None, "ru", 6, "infra", "Mail.ru verification"),
    ("enamad", None, "fa", 8, "infra", "eNamad (Iranian e-commerce trust seal)"),
    ("samandehi", None, "fa", 8, "infra", "Samandehi (Iranian site registration)"),
    ("naver-site-verification", None, "ko", 5, "infra", "verified with Naver"),
]

# ---------------------------------------------------------------------------
# Visible-text / legal registration markers
# ---------------------------------------------------------------------------
# (regex, region, weight, tier, note)
TEXT_MARKERS = [
    (r"(京|津|沪|渝|冀|豫|云|辽|黑|湘|皖|鲁|新|苏|浙|赣|鄂|桂|甘|晋|蒙|陕|吉|闽|贵|粤|青|藏|川|宁|琼)ICP(备|证)\s*\d+",
     "zh-Hans", 10, "infra", "Chinese ICP licence number (site registered with China's MIIT)"),
    (r"公网安备\s*\d+", "zh-Hans", 10, "infra", "Chinese Public Security Bureau web filing number"),
    (r"\bICP\s*(备|証|证)", "zh-Hans", 7, "infra", "ICP filing reference"),
    (r"\bИНН\s*:?\s*\d{10,12}", "ru", 8, "infra", "Russian taxpayer ID (INN)"),
    (r"\bОГРН(ИП)?\s*:?\s*\d{13,15}", "ru", 8, "infra", "Russian state registration number (OGRN)"),
    (r"\d{4}年\d{1,2}月\d{1,2}日", "zh-Hans", 3, "content", "Chinese/Japanese date format"),
]

# ---------------------------------------------------------------------------
# Time zones / locales in code
# ---------------------------------------------------------------------------
TZ_NAMES = {
    "Asia/Shanghai": "zh-Hans", "Asia/Chongqing": "zh-Hans", "Asia/Chungking": "zh-Hans",
    "Asia/Harbin": "zh-Hans", "Asia/Urumqi": "zh-Hans", "PRC": "zh-Hans",
    "Asia/Hong_Kong": "zh-Hant", "Asia/Taipei": "zh-Hant", "Asia/Macau": "zh-Hant",
    "Europe/Moscow": "ru", "Europe/Minsk": "ru", "Europe/Kyiv": "uk", "Europe/Kiev": "uk",
    "Asia/Tehran": "fa", "Iran": "fa", "Asia/Pyongyang": "ko", "Asia/Seoul": "ko",
    "Asia/Tokyo": "ja", "Asia/Bangkok": "th", "Asia/Yangon": "my", "Asia/Rangoon": "my",
    "Asia/Ho_Chi_Minh": "vi", "Europe/Istanbul": "tr",
}

# Time zones used for the timestamp working-hours analysis.
TIMING_ZONES = [
    ("Asia/Shanghai", "Beijing (UTC+8)", "zh-Hans"),
    ("Europe/Moscow", "Moscow (UTC+3)", "ru"),
    ("Asia/Tehran", "Tehran (UTC+3:30)", "fa"),
    ("Asia/Pyongyang", "Pyongyang (UTC+9)", "ko"),
    ("Europe/London", "London", "en"),
    ("America/New_York", "US Eastern", "en"),
    ("America/Los_Angeles", "US Pacific", "en"),
]

# Endonyms used to recognise a language switcher.
ENDONYMS = {
    "English": "en", "中文": "zh-Hans", "简体中文": "zh-Hans", "简体": "zh-Hans",
    "繁體中文": "zh-Hant", "繁體": "zh-Hant", "正體中文": "zh-Hant", "日本語": "ja",
    "한국어": "ko", "Русский": "ru", "Українська": "uk", "فارسی": "fa",
    "العربية": "ar", "اردو": "ur", "עברית": "he", "ไทย": "th", "မြန်မာ": "my",
    "Tiếng Việt": "vi", "Türkçe": "tr", "Español": "es", "Français": "fr",
    "Deutsch": "de", "Português": "pt", "Italiano": "it", "Polski": "pl",
    "Bahasa Indonesia": "id", "Bahasa Melayu": "ms", "हिन्दी": "hi",
    "Nederlands": "nl", "Tagalog": "tl", "Filipino": "tl", "ខ្មែរ": "km",
    "ລາວ": "lo", "Қазақша": "kk", "O'zbekcha": "uz",
}

# ---------------------------------------------------------------------------
# Romanised identifiers (class names, ids, file names, URL paths)
# ---------------------------------------------------------------------------
# Common multi-syllable pinyin words developers use for page sections.
PINYIN = {
    "shouye", "xinwen", "guanyu", "guanyuwomen", "lianxi", "lianxiwomen",
    "chanpin", "gongsi", "denglu", "zhuce", "sousuo", "fenlei", "liebiao",
    "xiangqing", "tupian", "wenzhang", "yonghu", "dingdan", "gouwuche",
    "jianjie", "zhaopin", "fuwu", "anli", "dongtai", "gonggao", "tongzhi",
    "zixun", "shipin", "xiazai", "shangpin", "huiyuan", "zhifu", "dizhi",
    "dianhua", "youxiang", "mima", "tijiao", "quxiao", "queding", "fanhui",
    "shanchu", "bianji", "xiugai", "tianjia", "baocun", "chaxun", "neirong",
    "biaoti", "daohang", "lunbo", "dibu", "toubu", "caidan", "zhuye",
    "geren", "zhongxin", "shezhi", "xiaoxi", "pinglun", "dianzan",
    "fenxiang", "guanzhu", "fensi", "toupiao", "qianming", "qianmin",
    "huodong", "zhuanti", "yaowen", "redian", "tuijian", "remen",
    "zuixin", "jingxuan", "gengduo", "shuju", "tongji", "baobiao",
    "rizhi", "quanxian", "juese", "bumen", "yuangong", "kehu",
    "shoujihao", "yanzhengma", "dengluye", "zhuceye", "xinxi", "jieshao",
    "wenti", "bangzhu", "fankui", "jubao", "shenhe", "fabu", "laiyuan",
    "zuozhe", "riqi", "shijian", "zhuangtai", "leixing", "mingcheng",
    "miaoshu", "beizhu", "jine", "shuliang", "jiage", "kucun", "pinpai",
}

# Common Russian transliterations used in class names / paths.
RU_TRANSLIT = {
    "glavnaya", "glavnaja", "novosti", "kontakty", "kontakti", "o-nas",
    "onas", "o_nas", "uslugi", "tovary", "tovar", "korzina", "katalog-tovarov",
    "otzyvy", "otzivi", "stranica", "stranitsa", "vojti", "voiti", "vhod",
    "registraciya", "registratsiya", "poisk", "zakaz", "oplata", "dostavka",
    "nashi", "raboty", "portfolio-rabot", "prajs", "prais", "ceny", "tseny",
    "statya", "stati", "statji", "kommentarii", "podpiska", "obratnaya-svyaz",
    "obratnaya", "svyaz", "zayavka", "zajavka", "lichnyj-kabinet", "kabinet",
    "polzovatel", "nastrojki", "shapka", "podval", "menyu", "knopka",
    "zagolovok", "opisanie", "kartinka",
}

# Simplified / Traditional pairs used to tell the two scripts apart.
SIMP_TRAD_PAIRS = (
    "们們 这這 个個 来來 时時 说說 为為 国國 会會 学學 发發 经經 么麼 对對 过過 长長 "
    "问問 后後 没沒 还還 现現 开開 进進 动動 见見 关關 点點 头頭 样樣 实實 与與 东東 "
    "车車 书書 爱愛 门門 马馬 鸟鳥 体體 乐樂 网網 话話 请請 选選 认認 识識 让讓 设設 "
    "计計 组組 织織 统統 钱錢 业業 产產 务務 电電 视視 总總 数數 据據 页頁 码碼 录錄 "
    "删刪 编編 辑輯 确確 册冊 搜搜 签簽 宪憲 众眾 华華 历歷 运運 们們 应應 级級 "
    "热熱 闻聞 论論 评評 区區 际際 观觀 战戰 军軍 伤傷 价價 钟鐘 区區 广廣 场場 "
    "报報 纸紙 节節 线線 难難 赞讚 历歷 记記 账賬 户戶 灵靈 万萬 亿億 处處 务務 "
    "义義 权權 证證 访訪 联聯 络絡 简簡 讯訊 务務 导導 测測 试試 验驗 质質 构構"
)

SIMPLIFIED_ONLY = set()
TRADITIONAL_ONLY = set()
for _pair in SIMP_TRAD_PAIRS.split():
    if len(_pair) == 2 and _pair[0] != _pair[1]:
        SIMPLIFIED_ONLY.add(_pair[0])
        TRADITIONAL_ONLY.add(_pair[1])

# IP / ASN organisation names (from ipinfo-style lookups)
# (substring lowercased, region, weight, note)
ASN_ORGS = [
    ("alibaba", "zh-Hans", 5, "Alibaba Cloud"),
    ("aliyun", "zh-Hans", 5, "Alibaba Cloud"),
    ("tencent", "zh-Hans", 5, "Tencent Cloud"),
    ("huawei", "zh-Hans", 5, "Huawei Cloud"),
    ("baidu", "zh-Hans", 5, "Baidu"),
    ("chinanet", "zh-Hans", 6, "China Telecom"),
    ("china telecom", "zh-Hans", 6, "China Telecom"),
    ("china unicom", "zh-Hans", 6, "China Unicom"),
    ("china mobile", "zh-Hans", 6, "China Mobile"),
    ("ucloud", "zh-Hans", 5, "UCloud (Chinese)"),
    ("kingsoft", "zh-Hans", 5, "Kingsoft Cloud"),
    ("byteplus", "zh-Hans", 4, "BytePlus (ByteDance)"),
    ("bytedance", "zh-Hans", 4, "ByteDance"),
    ("volcano", "zh-Hans", 5, "Volcano Engine (ByteDance)"),
    ("yandex", "ru", 5, "Yandex"),
    ("selectel", "ru", 5, "Selectel"),
    ("beget", "ru", 5, "Beget"),
    ("timeweb", "ru", 5, "Timeweb"),
    ("reg.ru", "ru", 5, "REG.RU"),
    ("rostelecom", "ru", 5, "Rostelecom"),
    ("mail.ru", "ru", 5, "VK / Mail.ru"),
    ("vk ", "ru", 3, "VK"),
    ("ddos-guard", "ru", 4, "DDoS-Guard"),
    ("qrator", "ru", 5, "Qrator"),
    ("stormwall", "ru", 5, "StormWall"),
    ("arvan", "fa", 6, "ArvanCloud"),
    ("asiatech", "fa", 6, "Asiatech (Iran)"),
    ("pars online", "fa", 6, "Pars Online (Iran)"),
    ("shatel", "fa", 6, "Shatel (Iran)"),
    ("star joint stock company", "ko", 7, "Star JV (North Korea)"),
]

CDN_ORGS = ["cloudflare", "akamai", "fastly", "amazon", "cloudfront", "google",
            "microsoft", "azure", "bunny", "stackpath", "imperva", "incapsula",
            "edgecast", "vercel", "netlify", "github"]

COUNTRY_TO_REGION = {
    "CN": ("zh-Hans", 5), "HK": ("zh-Hans", 2), "MO": ("zh-Hant", 2),
    "TW": ("zh-Hant", 4), "RU": ("ru", 5), "BY": ("ru", 3), "IR": ("fa", 5),
    "KP": ("ko", 8),
}

# Domain registrars (from RDAP)
# (substring lowercased, region, weight, note)
REGISTRARS = [
    ("alibaba", "zh-Hans", 5, "Alibaba Cloud registrar"),
    ("hichina", "zh-Hans", 6, "HiChina (Alibaba) registrar"),
    ("west263", "zh-Hans", 6, "West.cn registrar"),
    ("chengdu west", "zh-Hans", 6, "West.cn registrar"),
    ("xin net", "zh-Hans", 6, "Xin Net registrar"),
    ("xinnet", "zh-Hans", 6, "Xin Net registrar"),
    ("dnspod", "zh-Hans", 5, "DNSPod (Tencent) registrar"),
    ("tencent", "zh-Hans", 5, "Tencent Cloud registrar"),
    ("22net", "zh-Hans", 6, "22.cn registrar"),
    ("ename", "zh-Hans", 5, "eName registrar"),
    ("ename technology", "zh-Hans", 6, "eName registrar"),
    ("35 technology", "zh-Hans", 6, "35.com registrar"),
    ("bizcn", "zh-Hans", 6, "Bizcn registrar"),
    ("juming", "zh-Hans", 6, "Juming registrar"),
    ("gname", "zh-Hans", 3, "Gname (Singapore, popular with Chinese registrants)"),
    ("reg.ru", "ru", 6, "REG.RU registrar"),
    ("registrar of domain names reg.ru", "ru", 6, "REG.RU registrar"),
    ("ru-center", "ru", 6, "RU-CENTER registrar"),
    ("regional network information center", "ru", 6, "RU-CENTER registrar"),
    ("r01", "ru", 5, "R01 registrar"),
    ("beget", "ru", 5, "Beget registrar"),
    ("webnames", "ru", 5, "Webnames.ru registrar"),
    ("2domains", "ru", 5, "2domains.ru registrar"),
    ("onlinenic", "zh-Hans", 3, "OnlineNIC (Chinese-owned)"),
    ("nicenic", "zh-Hans", 3, "NiceNIC (Hong Kong)"),
    ("todaynic", "zh-Hans", 4, "Todaynic (Chinese)"),
    ("hkdns", "zh-Hans", 3, "HKDNS"),
]
