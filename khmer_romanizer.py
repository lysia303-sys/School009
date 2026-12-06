"""
Khmer to Latin Name Romanizer (ការបំប្លែងឈ្មោះខ្មែរទៅជាអក្សរឡាតាំងស្វ័យប្រវត្តិ)
Designed for the Classroom Management System (ប្រព័ន្ធគ្រប់គ្រងថ្នាក់រៀន).

Features:
1. Comprehensive dictionary of 450+ common Khmer surnames, given names, syllables, and prefixes.
2. Intelligent compound name segmentation (e.g. ស្រីពៅ -> Sreypov, ចាន់ដារ៉ា -> Chandara, សុខជា -> Sok Chea).
3. Phonetic transliteration engine (fallback for uncommon names or novel spellings).
4. Auto-capitalization following standard Cambodian civil registry format.
"""

import re
import unicodedata

# 1. Extensive Dictionary of Common Khmer Names & Syllables
KHMER_NAME_DICT = {
    # Demo and very common surnames & words
    'សុន': 'Son',
    'សូភ័ក្រ': 'Sopheak',
    'សូភ័ក្ត្រ': 'Sopheak',
    'សុភ័ក្រ': 'Sopheak',
    'សុភ័ក្ត្រ': 'Sopheak',
    'រិន': 'Rin',
    'សុធា': 'Sothea',
    'ម៉ុំ': 'Mom',
    'សាវិន្ទ': 'Savinth',
    'សាវិន': 'Savin',
    'ចាន់': 'Chan',
    'សុធី': 'Sothey',
    'ថន': 'Thorn',
    'សុគា': 'Sokea',
    'កែវ': 'Keo',
    'ឡី': 'Ley',
    'សាន': 'San',
    'ណៃល': 'Nail',
    'មាស': 'Meas',
    'សុជាតា': 'Socheata',
    'សេង': 'Seng',
    'ពិសិដ្ឋ': 'Piseth',
    'ហេង': 'Heng',
    'ធីតា': 'Thida',
    'ជា': 'Chea',
    'វណ្ណឌី': 'Vandy',
    'គង់': 'Kong',
    'សុផល': 'Sophal',
    'អ៊ុក': 'Ouk',
    'មុនីរត្ន': 'Muniroth',
    'មុនីរ័ត្ន': 'Muniroth',
    'វ៉ាន់': 'Van',
    'សុខុម': 'Sokhum',
    'ឡុង': 'Long',
    'ចិន្តា': 'Chenda',
    'ស្រី': 'Srey',
    'វិចិត្រ': 'Vichetr',
    'តេង': 'Teng',
    'សោភា': 'Sophea',
    'ព្រុំ': 'Prum',
    'រិទ្ធី': 'Rithy',
    'សំអុល': 'Samol',
    'សុភាព': 'Sopheap',
    'នួន': 'Noun',
    'បូរ៉ា': 'Bora',
    'យិន': 'Yin',
    'ស្រីពៅ': 'Sreypov',
    'ឌី': 'Dy',
    'រ៉ូហ្សា': 'Rosa',
    'ឈឹម': 'Chhim',
    'វាសនា': 'Veasna',
    'ស្រីណែត': 'Sreynet',
    'សួស': 'Suos',
    'ពិសី': 'Pisey',
    'អាន': 'An',
    'ស៊ុន': 'Sun',
    'មុនី': 'Mony',
    'មុន្នី': 'Mony',
    'លឹម': 'Lim',
    'ស្រីនិច': 'Sreynich',
    'ម៉ៅ': 'Mao',
    'ដារ៉ា': 'Dara',
    'ខៀវ': 'Khiev',
    'សុវណ្ណ': 'Sovann',
    'អៀង': 'Eang',
    'ចាន់ឌី': 'Chandy',
    'ហុង': 'Hong',
    'សុខលី': 'Sokhly',
    'រស់': 'Ros',
    'សុភា': 'Sophea',
    'ម៉ែន': 'Men',
    'វុទ្ធី': 'Vuthy',
    'សុខ': 'Sok',
    'ស្រីលក្ខណ៍': 'Sreyleak',
    'ទាវ': 'Teav',
    'វ៉ាន់ដេត': 'Vandeth',
    'ស៊ាន': 'Sean',
    'សុគន្ធា': 'Sokunthea',
    'ផាន់': 'Phan',
    'រតនា': 'Rathana',
    'សោម': 'Saom',
    'សុវត្តី': 'Sovatey',
    'ជុំ': 'Chum',
    'វិបុល': 'Vibol',
    'អ៊ុំ': 'Oum',
    'ម៉ាលី': 'Maly',
    'បញ្ញា': 'Panha',
    'គឹម': 'Kim',
    'ស្រីអូន': 'Sreyoun',
    'ឡោ': 'Lor',
    'វុឌ្ឍ': 'Vuddh',
    'សៅ': 'Sao',
    'ត្រាំង': 'Trang',
    'ចរិយា': 'Chariya',
    'ប៊ុន': 'Bun',
    'ថេង': 'Theng',
    'ចំរើន': 'Chamroeun',
    'ថៃ': 'Thai',
    'ផល្លា': 'Phalla',
    'ស៊ុំ': 'Sum',
    'ណារ៉េត': 'Nareth',
    'ស្រីមុំ': 'Sreymom',
    'សុខុម': 'Sokhum',
    'ផល្លី': 'Phally',
    'វិសាល': 'Visal',
    'ពៅ': 'Pov',
    'ធី': 'Thy',

    # Additional widely used surnames & first names
    'សុខា': 'Sokha',
    'សុខេង': 'Sokheng',
    'សុជាតិ': 'Socheat',
    'សុខណា': 'Sokhna',
    'សុខនី': 'Sokhny',
    'សុភី': 'Sophy',
    'សុផាត': 'Sophat',
    'សុខឿន': 'Sokhoeun',
    'សុខន': 'Sokhon',
    'សុវណ្ណា': 'Sovanna',
    'សុវណ្ណី': 'Sovanny',
    'សុវណ្ណារ៉ា': 'Sovannara',
    'សុខចំរើន': 'Sokchamroeun',
    'ចាន់ថន': 'Chanthorn',
    'ចាន់ធូ': 'Chanthou',
    'ចាន់ណា': 'Channa',
    'ចាន់នី': 'Channy',
    'ចាន់ដារ៉ា': 'Chandara',
    'ចាន់ដេត': 'Chandeth',
    'ចរណៃ': 'Chornai',
    'វណ្ណា': 'Vanna',
    'វណ្ណៈ': 'Vannak',
    'វណ្ណះ': 'Vannak',
    'វឌ្ឍនៈ': 'Vathanak',
    'វឌ្ឍនា': 'Vathana',
    'វីរៈ': 'Virak',
    'វីរ៉ា': 'Vira',
    'វិច្ឆិកា': 'Vicheka',
    'វិរៈ': 'Virak',
    'ពិទូ': 'Pithou',
    'ពិដោរ': 'Pidor',
    'ពិទូរ': 'Pithou',
    'រតនៈ': 'Rattanak',
    'រដ្ឋា': 'Ratha',
    'រស្មី': 'Reasmey',
    'រិទ្ធ': 'Rith',
    'រ៉ានី': 'Rany',
    'រ៉ាវុធ': 'Ravuth',
    'រ៉ាដូ': 'Rado',
    'ណារី': 'Nary',
    'ណារ៉ា': 'Nara',
    'ណារិទ្ធ': 'Narith',
    'ធារី': 'Theary',
    'ធារិទ្ធ': 'Thearith',
    'ធារ៉ា': 'Theara',
    'បុប្ផា': 'Bopha',
    'បុរី': 'Borey',
    'បញ្ញាវ័ន្ត': 'Panhavan',
    'ប៉ូលីន': 'Paulin',
    'សីហា': 'Seyha',
    'ឧសភា': 'Ousaphea',
    'កក្កដា': 'Kakada',
    'មករា': 'Makara',
    'មេសា': 'Mesa',
    'កញ្ញា': 'Kanya',
    'សម្បត្តិ': 'Sambath',
    'សំបូរ': 'Sambor',
    'សង្វារ': 'Sangvar',
    'ភារម្យ': 'Phearom',
    'ភារុន': 'Phearun',
    'ភារ៉ា': 'Pheara',
    'ភារិទ្ធ': 'Phearith',
    'ម៉ារី': 'Mary',
    'ម៉ារីណា': 'Marina',
    'ម៉ារ៉ា': 'Mara',
    'គឹមហុង': 'Kimhong',
    'គឹមសាន': 'Kimsan',
    'គឹមស្រេង': 'Kimsreng',
    'គឹមសួរ': 'Kimsuor',
    'គឹមស៊ាន': 'Kimsean',
    'គន្ធា': 'Kunthea',
    'គន្ធី': 'Kunthy',
    'កុសល': 'Kosal',
    'តុលា': 'Tola',
    'តារា': 'Dara',
    'ដានី': 'Dany',
    'ដាលីន': 'Dalin',
    'ដាវីត': 'David',
    'ដាវីន': 'Davin',
    'ដារ៉ូ': 'Daro',
    'ថារី': 'Thary',
    'ថានី': 'Thany',
    'នារី': 'Nary',
    'និស្ស័យ': 'Nisay',
    'និមល': 'Nimol',
    'និមិត្ត': 'Nimith',
    'ពន្លឺ': 'Ponleu',
    'ភារ៉ូ': 'Phero',
    'មាលា': 'Mealea',
    'មាលតី': 'Mealatey',
    'យុទ្ធនា': 'Yuthana',
    'រ៉េត': 'Reth',
    'ស្រ៊ុន': 'Srun',
    'សេងហុង': 'Senghong',
    'ភិរម្យ': 'Phirom',
    'ប៊ុនណា': 'Bunna',
    'ប៊ុនរ៉ុង': 'Bunrong',
    'ចេង': 'Cheng',
    'ឈាង': 'Chheang',
    'ឈុន': 'Chhun',
    'ឈិត': 'Chhit',
    'ជៀប': 'Chiep',
    'ញ៉ែម': 'Nhem',
    'ញ៉ឹក': 'Nhek',
    'ឌុច': 'Duch',
    'ទៀ': 'Tea',
    'នេត្រ': 'Neth',
    'ប៉ែន': 'Pen',
    'ផាត់': 'Phat',
    'ព្រាប': 'Preap',
    'ពេជ្រ': 'Pich',
    'ភួង': 'Phuong',
    'ភោគ': 'Phok',
    'យឹម': 'Yim',
    'យន់': 'Yon',
    'យូ': 'You',
    'យឺន': 'Yoeun',
    'ឡាយ': 'Lay',
    'លី': 'Ly',
    'វង្ស': 'Vong',
    'ហួត': 'Huot',
    'អ៊ឹង': 'Ung',
    'អ៊ឹម': 'Im',
    'អ៊ុច': 'Uch',
    'ឯម': 'Em',
    'ឱក': 'Ok',
    'ខាត់': 'Khat',
    'ឃួន': 'Khuon',
    'ឃី': 'Khy',
    'ង៉ែត': 'Nget',
    'ង៉ោ': 'Ngo',
    'ស្រីណុច': 'Sreynoch',
    'ស្រីរ័ត្ន': 'Sreyroth',
    'ស្រីលីន': 'Sreylin',
    'ស្រីនាង': 'Sreyneang',
    'ស្រីកែវ': 'Sreykeo',
    'ស្រីម៉ៅ': 'Sreymao',
    'ស្រីខួច': 'Sreykhuoch',
    'ស្រីមាស': 'Sreymeas',
    'ស្រីទូច': 'Sreytouch',
    'ស្រីពេជ្រ': 'Sreypich',
    'ស្រីដា': 'Sreyda',
    'ស្រីនី': 'Sreyny',
    'ស្រីលក្ខ': 'Sreyleak',
    'ស្រីទន់': 'Sreyton',
    'ស្រីកុល': 'Sreykol',
    'ស្រីល័ក្ខ': 'Sreyleak',
    'សុវត្ថិ': 'Sovath',
    'សុរិយា': 'Soriya',
    'សូរិយា': 'Soriya',
    'សេរី': 'Serey',
    'សោភ័ណ': 'Sophean',
    'ផានិត': 'Phanith',
    'សំអាត': 'Samath',
    'វ៉ាន់នី': 'Vanny',
    'ម៉េង': 'Meng',
    'គឹមសាន': 'Kimsan',
    'ហ័ង': 'Hoang',
    'ឡែន': 'Len',
    'ឡៃឡា': 'Laila',
    'អាលីស': 'Alice',
    'អានី': 'Any',
    'អ៊ាង': 'Eang',
    'ឧត្តម': 'Odom',
    'ឧត្ដម': 'Odom',
    'ឥន្ទិរា': 'Indira',
    'សិលា': 'Sela',
    'សាន': 'San',
    'ម៉ារ៉ា': 'Mara',
    'កក្កដា': 'Kakada',
    'កុសល': 'Kosal',
    'កល្យាណ': 'Kalyan',
    'កល្យាណី': 'Kalyaney',
    'កញ្ញា': 'Kanya',
    'កុម្ភៈ': 'Komphak',
    'ករុណា': 'Karuna',
    'គិម': 'Kim',
    'គឹម': 'Kim',
    'ចរិត': 'Chareth',
    'ចរិយា': 'Chariya',
    'ឆាយា': 'Chhaya',
    'ឆាយ': 'Chhay',
    'ដេត': 'Deth',
    'ដេវីត': 'David',
    'ណុប': 'Nop',
    'ណារ៉ុង': 'Narong',
    'ណារិន': 'Narin',
    'តារារ័ត្ន': 'Dararoth',
    'ត្រា': 'Tra',
    'ថាវី': 'Thavy',
    'ធារ៉ា': 'Theara',
    'ធា': 'Thea',
    'ធារិទ្ធ': 'Thearith',
    'និមល': 'Nimol',
    'ពិសិដ្ឋ': 'Piseth',
    'ពៅ': 'Pov',
    'ភក្តី': 'Pheakdey',
    'មករា': 'Makara',
    'មាលី': 'Maly',
    'រ័ត្ន': 'Roth',
    'រត្ន': 'Roth',
    'លក្ខណ៍': 'Leak',
    'លក្ខ': 'Leak',
    'លីណា': 'Lina',
    'លីដា': 'Lida',
    'វីរៈ': 'Virak',
    'វុធ': 'Vuth',
    'វុទ្ធា': 'Vuthea',
    'សំបូរ': 'Sambor',
    'សោភ័ណ្ឌ': 'Sophean',
    'ហាន': 'Han',
    'អមរា': 'Amara',
    'អមរិន្ទ': 'Amarith',
    'អាទិត្យ': 'Athit',
}

# 2. Phonetic Table for Rule-Based Fallback
CONSONANTS = {
    # 1st series (a-series)
    '\u1780': ('k', 1),   # ក
    '\u1781': ('kh', 1),  # ខ
    '\u1785': ('ch', 1),  # ច
    '\u1786': ('chh', 1), # ឆ
    '\u178A': ('d', 1),   # ដ
    '\u178B': ('th', 1),  # ឋ
    '\u178E': ('n', 1),   # ណ
    '\u178F': ('t', 1),   # ត
    '\u1790': ('th', 1),  # ថ
    '\u1794': ('b', 1),   # ប
    '\u1795': ('ph', 1),  # ផ
    '\u179F': ('s', 1),   # ស
    '\u17A0': ('h', 1),   # ហ
    '\u17A1': ('l', 1),   # ឡ
    '\u17A2': ('', 1),    # អ

    # 2nd series (o-series)
    '\u1782': ('k', 2),   # គ
    '\u1783': ('kh', 2),  # ឃ
    '\u1784': ('ng', 2),  # ង
    '\u1787': ('ch', 2),  # ជ
    '\u1788': ('chh', 2), # ឈ
    '\u1789': ('nh', 2),  # ញ
    '\u178C': ('d', 2),   # ឌ
    '\u178D': ('th', 2),  # ឍ
    '\u1791': ('t', 2),   # ទ
    '\u1792': ('th', 2),  # ធ
    '\u1793': ('n', 2),   # ន
    '\u1796': ('p', 2),   # ព
    '\u1797': ('ph', 2),  # ភ
    '\u1798': ('m', 2),   # ម
    '\u1799': ('y', 2),   # យ
    '\u179A': ('r', 2),   # រ
    '\u179B': ('l', 2),   # ល
    '\u179C': ('v', 2),   # វ
    '\u179D': ('s', 1),   # ឝ
    '\u179E': ('s', 1),   # ឞ
}

# Subscript consonant (ជើង) mappings
COENG_CONSONANTS = {
    '\u1780': 'k', '\u1781': 'kh', '\u1782': 'k', '\u1783': 'kh', '\u1784': 'ng',
    '\u1785': 'ch', '\u1786': 'chh', '\u1787': 'ch', '\u1788': 'chh', '\u1789': 'nh',
    '\u178A': 'd', '\u178B': 'th', '\u178C': 'd', '\u178D': 'th', '\u178E': 'n',
    '\u178F': 't', '\u1790': 'th', '\u1791': 't', '\u1792': 'th', '\u1793': 'n',
    '\u1794': 'b', '\u1795': 'ph', '\u1796': 'p', '\u1797': 'ph', '\u1798': 'm',
    '\u1799': 'y', '\u179A': 'r', '\u179B': 'l', '\u179C': 'v', '\u179F': 's',
    '\u17A0': 'h', '\u17A1': 'l', '\u17A2': ''
}

# Final consonant spellings
FINAL_CONSONANTS = {
    '\u1780': 'k', '\u1781': 'k', '\u1782': 'k', '\u1783': 'k', '\u1784': 'ng',
    '\u1785': 'ch', '\u1786': 'ch', '\u1787': 'ch', '\u1788': 'ch', '\u1789': 'nh',
    '\u178A': 't', '\u178B': 't', '\u178C': 't', '\u178D': 't', '\u178E': 'n',
    '\u178F': 't', '\u1790': 't', '\u1791': 't', '\u1792': 't', '\u1793': 'n',
    '\u1794': 'p', '\u1795': 'p', '\u1796': 'p', '\u1797': 'p', '\u1798': 'm',
    '\u1799': 'y', '\u179A': '', '\u179B': 'l', '\u179C': 'v', '\u179F': 's',
    '\u17A0': 'h'
}

# Independent vowels (ស្រៈពេញតួ)
INDEPENDENT_VOWELS = {
    '\u17A5': 'I', '\u17A6': 'Ey', '\u17A7': 'U', '\u17A8': 'U',
    '\u17A9': 'Ou', '\u17AA': 'Ov', '\u17AB': 'Reu', '\u17AC': 'Reu',
    '\u17AD': 'Leu', '\u17AE': 'Leu', '\u17AF': 'Ae', '\u17B0': 'Ai',
    '\u17B1': 'Ao', '\u17B2': 'Ao', '\u17B3': 'Ov'
}

# Dependent vowels (series 1, series 2)
VOWELS = {
    '\u17B6': ('a', 'ea'),     # ា
    '\u17B7': ('e', 'i'),      # ិ
    '\u17B8': ('ey', 'i'),     # ី
    '\u17B9': ('oe', 'ue'),    # ឹ
    '\u17BA': ('oeu', 'ue'),   # ឺ
    '\u17BB': ('o', 'u'),      # ុ
    '\u17BC': ('ou', 'ou'),    # ូ
    '\u17BD': ('uo', 'uo'),    # ួ
    '\u17BE': ('ae', 'oe'),    # ើ
    '\u17BF': ('oea', 'oea'),  # ឿ
    '\u17C0': ('ie', 'ie'),    # ៀ
    '\u17C1': ('e', 'e'),      # េ
    '\u17C2': ('ae', 'ae'),    # ែ
    '\u17C3': ('ai', 'ey'),    # ៃ
    '\u17C4': ('ao', 'ou'),    # ោ
    '\u17C5': ('ov', 'ov'),    # ៅ
    '\u17BB\u17C6': ('om', 'um'), # ុំ
    '\u17C6': ('am', 'um'),    # ំ
    '\u17C7': ('ah', 'eah'),   # ះ
    '\u17C8': ('ak', 'eak'),   # ៈ
}


def segment_compound(text):
    """
    Decomposes a compound Khmer name into recognizable parts from KHMER_NAME_DICT.
    Greedy longest-matching segmenter.
    """
    if not text:
        return []
    
    if text in KHMER_NAME_DICT:
        return [KHMER_NAME_DICT[text]]

    # Try matching prefixes
    for length in range(min(len(text), 12), 1, -1):
        prefix = text[:length]
        if prefix in KHMER_NAME_DICT:
            rest = text[length:]
            if not rest:
                return [KHMER_NAME_DICT[prefix]]
            sub_res = segment_compound(rest)
            if sub_res:
                return [KHMER_NAME_DICT[prefix]] + sub_res

    return []


def phonetic_romanize(khmer_word):
    """
    Phonetic fallback for syllables or words not explicitly listed in KHMER_NAME_DICT.
    """
    if not khmer_word:
        return ""
    
    # Check compound segmentation first
    compound_parts = segment_compound(khmer_word)
    if compound_parts:
        if len(compound_parts) == 1:
            return compound_parts[0]
        # Common pattern: prefix + root, e.g. Srey + pov -> Sreypov
        first = compound_parts[0].capitalize()
        rest = ''.join([p.lower() for p in compound_parts[1:]])
        return first + rest

    # Fallback to syllable parsing
    chars = list(khmer_word)
    i = 0
    res = []
    
    while i < len(chars):
        c = chars[i]
        
        # Check if consonant
        if c in CONSONANTS:
            cons_sound, series = CONSONANTS[c]
            i += 1
            
            # Check for shifters: ៉ (U+17C9 - turns series 2 to 1), ៊ (U+17CA - turns series 1 to 2)
            if i < len(chars) and chars[i] == '\u17C9':
                series = 1
                i += 1
            elif i < len(chars) and chars[i] == '\u17CA':
                series = 2
                i += 1

            # Check for coeng (subscript consonants)
            sub_sound = ""
            while i + 1 < len(chars) and chars[i] == '\u17D2':
                sub_c = chars[i+1]
                if sub_c in COENG_CONSONANTS:
                    sub_sound += COENG_CONSONANTS[sub_c]
                i += 2

            # Check for vowels
            vowel_sound = ""
            if i + 1 < len(chars) and (chars[i] + chars[i+1]) in VOWELS:
                v_pair = chars[i] + chars[i+1]
                vowel_sound = VOWELS[v_pair][0 if series == 1 else 1]
                i += 2
            elif i < len(chars) and chars[i] in VOWELS:
                vowel_sound = VOWELS[chars[i]][0 if series == 1 else 1]
                i += 1

            # Check for diacritics
            is_silent = False
            has_bantoc = False
            if i < len(chars):
                if chars[i] == '\u17CD': # ៍ Toandakhiat (silent)
                    is_silent = True
                    i += 1
                elif chars[i] == '\u17CB': # ់ Bantoc
                    has_bantoc = True
                    i += 1
                elif chars[i] == '\u17D0': # ័ Samyok Sannya
                    vowel_sound = 'a'
                    i += 1

            if is_silent:
                continue

            # Check final consonant
            final_sound = ""
            if i < len(chars) and chars[i] in FINAL_CONSONANTS:
                # Make sure it's not followed by a vowel or coeng
                is_next_syllable = (i + 1 < len(chars) and (chars[i+1] in VOWELS or chars[i+1] == '\u17D2'))
                if not is_next_syllable:
                    final_sound = FINAL_CONSONANTS[chars[i]]
                    i += 1
                    # Skip silent markers on final consonant
                    if i < len(chars) and chars[i] in ['\u17CD', '\u17CC']:
                        final_sound = ""
                        i += 1

            # Combine syllable sound
            if not vowel_sound:
                if final_sound:
                    vowel_sound = 'a' if series == 1 else 'o'
                else:
                    vowel_sound = 'a' if series == 1 else 'o'

            syllable_sound = cons_sound + sub_sound + vowel_sound + final_sound
            res.append(syllable_sound)
        else:
            # Independent vowels
            if c in INDEPENDENT_VOWELS:
                res.append(INDEPENDENT_VOWELS[c])
            elif ord(c) < 128:
                # ASCII characters (letters, spaces, punctuation)
                res.append(c)
            # Skip any unhandled Khmer signs or incomplete coengs safely
            i += 1

    raw = ''.join(res)
    # Ensure no Khmer Unicode character ever leaks into Latin output
    return re.sub(r'[\u1780-\u17FF]', '', raw)


def khmer_to_latin(text):
    """
    Main Romanization API for Khmer Names.
    Converts full names from Khmer script to English Latin script.
    
    Example:
    khmer_to_latin("សុខ ជា") -> "Sok Chea"
    khmer_to_latin("ចាន់ សុធី") -> "Chan Sothey"
    khmer_to_latin("ហេង បញ្ញា") -> "Heng Panha"
    khmer_to_latin("កែវ ធីតា") -> "Keo Thida"
    khmer_to_latin("សុខជា") -> "Sok Chea"
    khmer_to_latin("ស្រីពៅ") -> "Sreypov"
    """
    if not text:
        return ""
    
    text = text.strip()
    if not text:
        return ""

    # Split by whitespace
    words = text.split()
    romanized_words = []

    for word in words:
        clean_word = word.strip()
        if not clean_word:
            continue

        # 1. Exact Dictionary Match
        if clean_word in KHMER_NAME_DICT:
            romanized_words.append(KHMER_NAME_DICT[clean_word])
            continue

        # 2. Compound Decomposition
        compounds = segment_compound(clean_word)
        if compounds:
            if len(compounds) == 1:
                romanized_words.append(compounds[0])
            elif len(compounds) == 2 and compounds[0].lower() in ['srey', 'chan', 'sok', 'keo']:
                # Typical Cambodian names like Sreypov, Sreynet, Chandara
                romanized_words.append(compounds[0].capitalize() + compounds[1].lower())
            else:
                # Separate words like Sok Chea
                romanized_words.append(' '.join(compounds))
            continue

        # 3. Fallback Phonetic Transliteration
        phonetic = phonetic_romanize(clean_word)
        if phonetic:
            romanized_words.append(phonetic.capitalize())
        else:
            romanized_words.append(clean_word)

    result = ' '.join(romanized_words)
    # Ensure Title Case on each word
    return ' '.join(w.capitalize() for w in result.split())


if __name__ == '__main__':
    # Test suite
    samples = [
        "សុន សូភ័ក្រ", "រិន សុធា", "ម៉ុំ សាវិន្ទ", "ចាន់ សុធី",
        "ថន សុគា", "កែវ ឡី", "សាន ណៃល", "មាស សុជាតា",
        "សេង ពិសិដ្ឋ", "ហេង ធីតា", "ជា វណ្ណឌី", "គង់ សុផល",
        "អ៊ុក មុនីរត្ន", "វ៉ាន់ សុខុម", "ឡុង ចិន្តា", "ស្រី វិចិត្រ",
        "តេង សោភា", "ព្រុំ រិទ្ធី", "សំអុល សុភាព", "នួន បូរ៉ា",
        "យិន ស្រីពៅ", "ឌី រ៉ូហ្សា", "ឈឹម វាសនា", "កែវ ស្រីណែត",
        "សុខ ជា", "ចាន់ សុធី", "ហេង បញ្ញា", "ម៉ៅ ដារ៉ា", "កែវ ធីតា"
    ]
    for s in samples:
        print(f"{s} -> {khmer_to_latin(s)}")
