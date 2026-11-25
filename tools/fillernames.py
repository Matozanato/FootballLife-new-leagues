r"""the names Build gives a filler player, by the country the game shows next to him.

A new club starts with a squad mkplayers.py cloned from a shipped club, and every clone used
to be called "FL P00001", "FL P00002" ... Users hated those names, so Build now names each
filler from the two plain lists below: common first names and surnames of ordinary people of
Europe, the Americas, Africa and Asia, combined as "First Surname". They are written here by
hand, not taken from a player database, and the full names of famous footballers the lists
could make are left out (FAMOUS).

Every region in REGIONS has at least a thousand full names (first x surname); one that a world
could ever use up continues with two surnames ("First Surname Surname", as many Latin American
and Iberian players are named), which is millions of names, far above the game's player cap.

The name belongs to the player id and to the region of his nationality, not to the order of
the Build: name_for(pid, region) always gives the same name for the same id and region (a
fixed integer mix, not Python's randomized hash), so an Update does not rename a filler that
was already fine. candidates(pid, region) is that name and then the rest of the region pool
followed by the world pool, in a deterministic probe order, for lbplayers.name_fillers to move
a filler off a name a real player already has.

The country a player's Nationality value stands for is read from Country.bin (mkflags), and the
English name is mapped to a region by COUNTRY_REGION. Anything unknown, and every country this
table does not name, gets the world pool.
"""
import re
import unicodedata

import pesdb

# ---- the pools -----------------------------------------------------------------------------
# A pool is ordinary common names of the region; combinations with FAMOUS are filtered out when
# the pools are built. They are deliberately broad: a country's names are not all alike, and an
# odd but plausible name is better than the same FL P name on every squad.

FIRSTS = {
    # Croatia, Serbia, Bosnia, Slovenia, Montenegro, North Macedonia
    "exyu": (
        "Ante", "Marko", "Ivan", "Luka", "Josip", "Stipe", "Matej", "Petar", "Tomislav",
        "Nikola", "Filip", "Marin", "Dario", "Igor", "Goran", "Zoran", "Bojan", "Branimir",
        "Damir", "Dragan", "Emil", "Hrvoje", "Jakov", "Karlo", "Kristijan", "Mihael", "Milan",
        "Mladen", "Nenad", "Ognjen", "Predrag", "Robert", "Sandro", "Sasa", "Slaven", "Srdjan",
        "Vedran", "Viktor", "Vladimir", "Zdravko", "Zlatko", "Andrej", "Blaz", "Jure", "Primoz",
        "Rok", "Tadej", "Ales", "Matevz", "Borut", "Dejan", "Vlatko", "Stefan", "Aleksandar",
        "Vuk", "Lazar", "Milos", "Nemanja", "Uros", "Dusan", "Filip", "Nikola", "Marko", "Ivan",
        "Luka", "Petar", "Stefan", "Aleksa", "Bogdan", "Mihajlo", "Pavle", "Relja", "Vukan",
        "Dorde", "Mitar", "Novak", "Rade", "Stanko", "Zarko",
    ),
    # Poland, Czechia, Slovakia, Russia, Ukraine, Bulgaria (Latin spelling)
    "slavic": (
        "Adam", "Aleksandr", "Andrei", "Anton", "Artem", "Bogdan", "Borislav", "Dmitri",
        "Dominik", "Filip", "Igor", "Ivan", "Jakub", "Jan", "Jaroslav", "Jiri", "Kamil",
        "Karel", "Kirill", "Lukasz", "Marek", "Mateusz", "Mikhail", "Milan", "Nikolai", "Oleg",
        "Patrik", "Pavel", "Piotr", "Radek", "Roman", "Sergei", "Stanislav", "Tomas", "Viktor",
        "Vladimir", "Wojciech", "Zdenek", "Denis", "Miroslav", "Svetoslav", "Todor", "Vasil",
        "Yuri", "Yaroslav", "Bohdan", "Mykola", "Oleksandr", "Petro", "Rostislav", "Szymon",
        "Krzysztof", "Andrzej", "Tomasz", "Michal", "Marcin", "Grzegorz", "Pawel", "Dawid",
        "Matej", "Martin", "Jozef", "Lubos", "Radoslav", "Vojtech", "Ondrej", "Vaclav",
    ),
    # Germany, Netherlands, Austria, Switzerland, Luxembourg
    "german": (
        "Alexander", "Andreas", "Armin", "Bastian", "Benjamin", "Bernd", "Christian",
        "Christoph", "Daniel", "David", "Dennis", "Dieter", "Dominik", "Elias", "Emil", "Erik",
        "Fabian", "Felix", "Florian", "Frank", "Georg", "Gustav", "Hannes", "Hans", "Harald",
        "Heinz", "Henrik", "Jakob", "Jan", "Jens", "Joachim", "Jonas", "Julian", "Kai", "Karl",
        "Klaas", "Klaus", "Lars", "Leon", "Lukas", "Marcel", "Marco", "Marius", "Markus",
        "Martin", "Matthias", "Max", "Michael", "Nico", "Nils", "Oliver", "Oskar", "Patrick",
        "Paul", "Peter", "Philip", "Rainer", "Ralf", "Rene", "Robert", "Rudolf", "Samuel",
        "Sandro", "Sebastian", "Simon", "Stefan", "Sven", "Thomas", "Tim", "Tobias", "Uwe",
        "Volker", "Werner", "Wilhelm", "Wolfgang", "Daan", "Bram", "Jeroen", "Kees", "Pieter",
        "Ruben", "Sem", "Thijs", "Wout", "Lukas", "Florian", "Fabian", "Matthias", "Andreas",
    ),
    # Norway, Sweden, Denmark, Finland, Iceland
    "nordic": (
        "Anders", "Andreas", "Anton", "Arvid", "Axel", "Bjorn", "Casper", "Christian", "Daniel",
        "Elias", "Emil", "Erik", "Espen", "Filip", "Fredrik", "Gustav", "Hakan", "Hans",
        "Henrik", "Hugo", "Isak", "Jakob", "Jan", "Jens", "Joakim", "Johan", "Jonas", "Kasper",
        "Klas", "Kristian", "Lars", "Leif", "Magnus", "Mats", "Mikael", "Nils", "Ola", "Olav",
        "Oliver", "Oskar", "Patrik", "Per", "Rasmus", "Rune", "Samuel", "Sebastian", "Simon",
        "Stefan", "Stig", "Sven", "Tobias", "Tomas", "Viktor", "Aksel", "Eero", "Juhani",
        "Mikko", "Olli", "Pekka", "Sami", "Timo", "Ville", "Jon", "Aron", "Einar", "Gunnar",
        "Halvard", "Ivar", "Kjell", "Odd", "Ragnar", "Sigurd", "Snorre", "Svein", "Tor",
        "Trygve", "Vidar", "Emil", "Erik", "Filip", "Hugo",
    ),
    # England, Ireland, Scotland, Wales, USA, Australia, New Zealand, Canada
    "anglo": (
        "Aaron", "Adam", "Adrian", "Alan", "Albert", "Alex", "Andrew", "Anthony", "Arthur",
        "Benjamin", "Brian", "Callum", "Cameron", "Charles", "Christopher", "Connor", "Daniel",
        "David", "Declan", "Dennis", "Derek", "Dominic", "Duncan", "Edward", "Elliot", "Eric",
        "Ethan", "Frank", "Frederick", "Gareth", "Gary", "George", "Gordon", "Graham",
        "Gregory", "Harry", "Henry", "Hugh", "Ian", "Jack", "Jacob", "James", "Jason",
        "Jeremy", "John", "Jonathan", "Joseph", "Joshua", "Keith", "Kenneth", "Kevin", "Liam",
        "Luke", "Malcolm", "Mark", "Martin", "Matthew", "Michael", "Nathan", "Neil", "Nicholas",
        "Nigel", "Oliver", "Owen", "Patrick", "Paul", "Peter", "Philip", "Richard", "Robert",
        "Rory", "Ryan", "Samuel", "Scott", "Sean", "Simon", "Stephen", "Steven", "Stuart",
        "Thomas", "Timothy", "Toby", "Trevor", "Victor", "William", "Zachary", "Angus",
        "Brodie", "Ewan", "Fraser", "Hamish", "Lachlan", "Riley", "Cooper", "Mason", "Hunter",
    ),
    # France, Belgium, Monaco
    "french": (
        "Adrien", "Alain", "Alexandre", "Alexis", "Antoine", "Arnaud", "Arthur", "Aurelien",
        "Baptiste", "Benjamin", "Benoit", "Bernard", "Bruno", "Cedric", "Charles", "Christophe",
        "Clement", "Cyril", "Damien", "Daniel", "David", "Denis", "Didier", "Dominique",
        "Emmanuel", "Eric", "Etienne", "Fabien", "Fabrice", "Florent", "Francois", "Frederic",
        "Gabriel", "Georges", "Gerald", "Gilles", "Gregory", "Guillaume", "Henri", "Hugo",
        "Jacques", "Jean", "Jerome", "Joel", "Jonathan", "Julien", "Laurent", "Leo", "Louis",
        "Luc", "Lucas", "Marc", "Marcel", "Mathieu", "Maxime", "Michel", "Nicolas", "Olivier",
        "Pascal", "Patrick", "Paul", "Philippe", "Pierre", "Quentin", "Raphael", "Raymond",
        "Remi", "Rene", "Romain", "Samuel", "Sebastien", "Serge", "Simon", "Stephane",
        "Sylvain", "Thibault", "Thierry", "Thomas", "Valentin", "Victor", "Vincent", "Xavier",
        "Yann", "Yves", "Arne", "Seppe", "Stijn", "Wannes",
    ),
    "italian": (
        "Alessandro", "Alessio", "Andrea", "Angelo", "Antonio", "Bruno", "Carlo", "Cesare",
        "Christian", "Claudio", "Daniele", "Dario", "Davide", "Diego", "Domenico", "Edoardo",
        "Emanuele", "Emilio", "Enrico", "Fabio", "Fabrizio", "Federico", "Filippo", "Francesco",
        "Gabriele", "Giacomo", "Gianluca", "Gianni", "Giorgio", "Giovanni", "Giulio",
        "Giuseppe", "Jacopo", "Leonardo", "Lorenzo", "Luca", "Luciano", "Luigi", "Marco",
        "Mario", "Massimo", "Matteo", "Mauro", "Michele", "Mirko", "Nicola", "Nicolo", "Paolo",
        "Pietro", "Raffaele", "Renato", "Riccardo", "Roberto", "Romano", "Salvatore", "Sandro",
        "Sergio", "Silvio", "Simone", "Stefano", "Tommaso", "Valerio", "Vincenzo", "Vittorio",
        "Alberto", "Aldo", "Amedeo", "Arturo", "Cristian", "Damiano", "Elia", "Ettore",
        "Gianmarco", "Guido", "Loris", "Manuel", "Marcello", "Mattia", "Nunzio", "Orazio",
        "Pierluigi", "Rocco", "Ruggero", "Sabino", "Tiziano", "Ugo", "Vito",
    ),
    "spanish": (
        "Alejandro", "Alvaro", "Andres", "Angel", "Antonio", "Arturo", "Carlos", "Cesar",
        "Daniel", "David", "Diego", "Eduardo", "Enrique", "Esteban", "Fernando", "Francisco",
        "Gabriel", "Gonzalo", "Guillermo", "Hugo", "Ignacio", "Iker", "Javier", "Jesus",
        "Joaquin", "Jorge", "Jose", "Juan", "Julio", "Lucas", "Luis", "Manuel", "Marcos",
        "Mario", "Martin", "Mateo", "Miguel", "Nicolas", "Pablo", "Pedro", "Rafael", "Raul",
        "Ricardo", "Roberto", "Rodrigo", "Ruben", "Salvador", "Samuel", "Santiago", "Sergio",
        "Tomas", "Victor", "Adrian", "Aitor", "Alberto", "Alfonso", "Aurelio", "Benito",
        "Borja", "Bruno", "Cristian", "Emilio", "Ernesto", "Felipe", "Gustavo", "Hector",
        "Ismael", "Jordi", "Julian", "Lorenzo", "Mauricio", "Maximiliano", "Orlando", "Ramon",
        "Sebastian", "Vicente", "Xavier", "Abel", "Agustin", "Aitor", "Alex", "Aurelio",
    ),
    # Portugal, Brazil
    "portuguese": (
        "Afonso", "Alexandre", "Andre", "Antonio", "Artur", "Bernardo", "Bruno", "Caio",
        "Carlos", "Cesar", "Daniel", "Davi", "Diego", "Diogo", "Duarte", "Eduardo", "Enzo",
        "Fabio", "Felipe", "Fernando", "Filipe", "Francisco", "Gabriel", "Goncalo",
        "Guilherme", "Gustavo", "Heitor", "Henrique", "Hugo", "Igor", "Joao", "Joaquim",
        "Jorge", "Jose", "Leandro", "Leonardo", "Lucas", "Luiz", "Manuel", "Marco", "Marcos",
        "Mario", "Mateus", "Matheus", "Miguel", "Murilo", "Nelson", "Nuno", "Otavio", "Paulo",
        "Pedro", "Rafael", "Raul", "Renato", "Ricardo", "Roberto", "Rodrigo", "Rui", "Samuel",
        "Sergio", "Thiago", "Tiago", "Tomas", "Vasco", "Vicente", "Vitor", "Wagner",
        "Washington", "Wellington", "Yuri", "Adriano", "Anderson", "Arthur", "Breno", "Caua",
        "Douglas", "Erick", "Fabricio", "Joaquim", "Manoel", "Marlon", "Nathan", "Ramon",
        "Vinicius",
    ),
    # Spanish-speaking Latin America
    "latam": (
        "Agustin", "Alejandro", "Andres", "Bautista", "Benjamin", "Bruno", "Camilo", "Carlos",
        "Cesar", "Cristian", "Daniel", "Dario", "David", "Diego", "Eduardo", "Emiliano",
        "Enrique", "Esteban", "Facundo", "Felipe", "Fernando", "Francisco", "Gaston",
        "Gonzalo", "Guillermo", "Gustavo", "Hernan", "Hugo", "Ignacio", "Javier", "Joaquin",
        "Jorge", "Jose", "Juan", "Julian", "Lautaro", "Leonel", "Lucas", "Luis", "Manuel",
        "Marcelo", "Mariano", "Martin", "Matias", "Mauricio", "Maximiliano", "Miguel",
        "Nahuel", "Nicolas", "Pablo", "Pedro", "Ramiro", "Ramon", "Raul", "Renato", "Ricardo",
        "Roberto", "Rodrigo", "Santiago", "Sebastian", "Sergio", "Thiago", "Tomas", "Valentin",
        "Xavier", "Adolfo", "Alonso", "Alvaro", "Armando", "Arturo", "Benicio", "Bernardo",
        "Ciro", "Cristobal", "Damian", "Emanuel", "Fabian", "Franco", "Gerardo", "Horacio",
        "Ivan", "Leandro", "Lorenzo", "Marcos", "Mario", "Mateo", "Orlando", "Patricio",
        "Rafael", "Ruben", "Salvador", "Ulises", "Vicente",
    ),
    "turkish": (
        "Ahmet", "Ali", "Arda", "Baris", "Berk", "Burak", "Cem", "Cemal", "Cenk", "Cihan",
        "Deniz", "Efe", "Emir", "Emre", "Enes", "Eren", "Erkan", "Erol", "Ertugrul", "Fatih",
        "Furkan", "Gokhan", "Hakan", "Hasan", "Ibrahim", "Ilker", "Ismail", "Kaan", "Kadir",
        "Kemal", "Kerem", "Levent", "Mahmut", "Mehmet", "Mert", "Metin", "Murat", "Mustafa",
        "Necati", "Nihat", "Okan", "Onur", "Orhan", "Ozan", "Ozgur", "Polat", "Recep", "Rifat",
        "Sabri", "Salih", "Selim", "Serkan", "Sinan", "Suleyman", "Tarik", "Tolga", "Tuncay",
        "Turgut", "Ugur", "Umut", "Volkan", "Yasin", "Yavuz", "Yusuf", "Zeki", "Bulent",
        "Caglar", "Dogan", "Engin", "Ferhat", "Goksel", "Huseyin", "Ilhan", "Koray", "Mesut",
        "Omer", "Osman", "Onder", "Sedat", "Servet", "Tamer", "Taner", "Ufuk", "Yigit",
        "Zafer",
    ),
    # North Africa and the Middle East
    "arabic": (
        "Ahmed", "Ali", "Amir", "Anas", "Ayman", "Bilal", "Faisal", "Farid", "Hamza",
        "Hassan", "Hussein", "Ibrahim", "Imad", "Ismail", "Karim", "Khalid", "Mahmoud",
        "Malik", "Mansour", "Mohamed", "Mohammed", "Mustafa", "Nabil", "Nasser", "Omar",
        "Osama", "Rachid", "Rashid", "Said", "Salem", "Sami", "Tarek", "Tarik", "Yasser",
        "Youssef", "Yusuf", "Zaid", "Zain", "Adel", "Adil", "Akram", "Amin", "Ayoub", "Aziz",
        "Fadi", "Fahad", "Hadi", "Hakim", "Hisham", "Idris", "Issa", "Jamil", "Kamel",
        "Khalil", "Latif", "Majid", "Marwan", "Mounir", "Nizar", "Rami", "Rayan", "Reda",
        "Riad", "Sabri", "Salah", "Samir", "Sultan", "Taha", "Wael", "Walid", "Yahya",
        "Younes", "Ziad", "Abdelkader", "Abderrahmane", "Bashir", "Fouad", "Jamal", "Kareem",
        "Nadir", "Noureddine", "Othman", "Sofiane",
    ),
    # West and Central Africa
    "westafrican": (
        "Aboubacar", "Adama", "Adebayo", "Ade", "Afolabi", "Ahmed", "Akeem", "Amani", "Amara",
        "Ayo", "Ayoub", "Bakary", "Bilal", "Boubacar", "Cheikh", "Chidi", "Chinedu", "Daouda",
        "Djibril", "Ebenezer", "Elhadji", "Emeka", "Emmanuel", "Femi", "Ibrahim", "Idrissa",
        "Ikechukwu", "Ikenna", "Issa", "Kofi", "Kwame", "Kwesi", "Lamine", "Lassana",
        "Mamadou", "Moussa", "Nana", "Obi", "Obinna", "Oumar", "Sekou", "Seydou",
        "Souleymane", "Tunde", "Yacine", "Yaw", "Youssouf", "Abdoulaye", "Abel", "Achille",
        "Alain", "Amadou", "Aristide", "Armand", "Benoit", "Blaise", "Cedric", "Cyrille",
        "Didier", "Dieudonne", "Edmond", "Franck", "Georges", "Gervais", "Herve", "Honore",
        "Jean", "Joel", "Jonas", "Koffi", "Kouadio", "Kouame", "Lucien", "Marcel", "Mathieu",
        "Michel", "Moise", "Pascal", "Patrice", "Paul", "Prosper", "Raoul", "Rene", "Rodrigue",
        "Serge", "Simon", "Stephane", "Sylvain", "Thierry", "Valentin", "Vincent", "Yao",
    ),
    # East and Southern Africa
    "eastsafrican": (
        "Amani", "Baraka", "Bakari", "Juma", "Kito", "Mosi", "Nuru", "Rafiki", "Salim",
        "Tumaini", "Zuberi", "Ayubu", "Emmanuel", "Samuel", "Daniel", "Joseph", "Michael",
        "Peter", "John", "James", "George", "David", "Charles", "Francis", "Patrick",
        "Stephen", "Simon", "Thomas", "William", "Robert", "Richard", "Edward", "Albert",
        "Martin", "Gabriel", "Raphael", "Elias", "Yohana", "Yakobo", "Musa", "Ibrahim",
        "Hassan", "Omar", "Ali", "Yusuf", "Said", "Salim", "Rashid", "Abdalla", "Athumani",
        "Hamisi", "Jabari", "Tafari", "Tendai", "Tinashe", "Tapiwa", "Farai", "Kuda",
        "Mpumelelo", "Sipho", "Thabo", "Themba", "Bongani", "Lunga", "Mandla", "Sibusiso",
        "Lwazi", "Tebogo", "Kagiso", "Neo", "Katlego", "Mpho", "Tshepo", "Andile", "Ayanda",
        "Bandile", "Lindo", "Sanele", "Siyabonga", "Vusi", "Zola",
    ),
    "japanese": (
        "Akira", "Daichi", "Daisuke", "Haruki", "Haruto", "Hideo", "Hikaru", "Hiroshi",
        "Hiroto", "Ichiro", "Jiro", "Kaito", "Kazuki", "Keisuke", "Kenji", "Kenta", "Koki",
        "Kota", "Masahiro", "Masato", "Masaya", "Minoru", "Naoki", "Noboru", "Riku", "Ryo",
        "Ryota", "Satoshi", "Shinji", "Shota", "Sota", "Takashi", "Takumi", "Taro", "Tatsuya",
        "Tetsuya", "Tomoya", "Toru", "Yamato", "Yasuo", "Yosuke", "Yuki", "Yuma", "Yusuke",
        "Aoi", "Hayato", "Itsuki", "Kazuma", "Makoto", "Nao", "Reo", "Sora", "Taiga",
        "Takuma", "Yuto", "Kenshin", "Ren", "Riku", "Haru", "Sosuke",
    ),
    "korean": (
        "Minjun", "Seojun", "Dohyun", "Jihoon", "Joon", "Hyun", "Junseo", "Taeyang",
        "Siwoo", "Geon", "Yujun", "Woojin", "Sunwoo", "Jihun", "Jinwoo", "Minsu",
        "Seungmin", "Jaehyun", "Donghyun", "Sungmin", "Yong", "Kyung", "Hyunsik", "Jae",
        "Jin", "Kyu", "Sang", "Won", "Young", "Hwan", "Chul", "Soo", "Min", "Hee", "Jung",
        "Dae", "Bum", "Il", "Kwang", "Seok", "Tae", "Ho", "Yun", "Chan", "Hyuk", "Seong",
        "Woo", "Hoon", "Sun", "Kang", "Dong", "Wook", "Suk", "Yul", "Nam", "Junho",
        "Minho", "Jiho", "Jisung", "Taehyun", "Seungho",
    ),
    "chinese": (
        "Wei", "Jun", "Hao", "Ming", "Lei", "Qiang", "Jian", "Yong", "Tao", "Peng", "Bin",
        "Chao", "Feng", "Gang", "Hui", "Jie", "Kai", "Le", "Liang", "Long", "Meng", "Ning",
        "Qi", "Qing", "Rui", "Shan", "Shen", "Shu", "Ting", "Wen", "Xiang", "Xiao", "Xin",
        "Xing", "Xue", "Yan", "Yang", "Yi", "Yin", "Ying", "Yu", "Yuan", "Yue", "Zhen",
        "Zheng", "Zhi", "Zhong", "Zhou", "Zhu", "Bo", "Cheng", "Dong", "Fu", "Guo", "Hong",
        "Hua", "Jin", "Kun", "Lin", "Ling", "Nan", "Ping", "Sheng", "Tian", "Wang", "Wu",
        "Xia", "Xiong", "Xu", "Yao", "Ye", "Zhao", "Qin", "Qiu",
    ),
    # any country without a region of its own
    "world": (
        "Adam", "Adrian", "Ahmed", "Alejandro", "Alex", "Ali", "Andrei", "Andres", "Antonio",
        "Arjun", "Carlos", "Chen", "Daniel", "David", "Diego", "Dmitri", "Eduardo", "Elias",
        "Emil", "Erik", "Faisal", "Felipe", "Filip", "Francisco", "Gabriel", "Hassan",
        "Hiroshi", "Ibrahim", "Ivan", "Jae", "Jakub", "Jan", "Javier", "Jin", "Joao", "Jonas",
        "Jose", "Juan", "Kaito", "Karim", "Kemal", "Khalid", "Kofi", "Lars", "Leon", "Liam",
        "Luca", "Lucas", "Luis", "Lukas", "Mahmoud", "Marco", "Marko", "Martin", "Mateo",
        "Mehmet", "Michael", "Miguel", "Milan", "Mohamed", "Moussa", "Nikola", "Omar",
        "Pablo", "Patrick", "Pedro", "Peter", "Rafael", "Rashid", "Ricardo", "Robert",
        "Rodrigo", "Samuel", "Santiago", "Sergei", "Sergio", "Simon", "Stefan", "Tomas",
        "Viktor", "Wei", "William", "Youssef", "Yuki", "Yusuf", "Zain",
    ),
}

LASTS = {
    "exyu": (
        "Horvat", "Kovac", "Babic", "Maric", "Juric", "Novak", "Vukovic", "Markovic",
        "Jovanovic", "Petrovic", "Nikolic", "Radic", "Tomic", "Pavlovic", "Stojanovic",
        "Simic", "Knezevic", "Vasic", "Lukic", "Milic", "Bozic", "Zoric", "Pavic", "Skoric",
        "Blazevic", "Grgic", "Peric", "Bilic", "Saric", "Matic", "Cvitanovic", "Brekalo",
        "Franic", "Kolar", "Knez", "Zajc", "Kralj", "Vidovic", "Sokol", "Bogdan", "Dujmic",
        "Erceg", "Filipovic", "Golub", "Hodzic", "Ivanisevic", "Jaksic", "Kljajic", "Lovric",
        "Mikulic", "Novosel", "Ostojic", "Pejic", "Radovanovic", "Sekulic", "Tadic", "Ugrin",
        "Vlahovic", "Zovko", "Bakic", "Dedic", "Hasanovic", "Jelic", "Kovacevic", "Lazic",
        "Milic", "Nedeljkovic", "Pavicevic", "Ristic", "Savic", "Vukic",
    ),
    "slavic": (
        "Nowak", "Kowalski", "Wisniewski", "Wojcik", "Kaminski", "Zielinski", "Szymanski",
        "Wozniak", "Dabrowski", "Kozlowski", "Jankowski", "Mazur", "Kwiatkowski", "Krawczyk",
        "Piotrowski", "Grabowski", "Pawlowski", "Michalski", "Nowicki", "Adamczyk", "Dudek",
        "Zajac", "Sikora", "Baran", "Rutkowski", "Ostrowski", "Tomaszewski", "Pietrzak",
        "Marciniak", "Dvorak", "Svoboda", "Novotny", "Prochazka", "Kucera", "Vesely", "Horak",
        "Nemec", "Pospisil", "Hajek", "Jelinek", "Kral", "Ruzicka", "Benes", "Fiala",
        "Sedlacek", "Dolezal", "Zeman", "Kolar", "Ivanov", "Petrov", "Sokolov", "Kozlov",
        "Morozov", "Volkov", "Solovyov", "Lebedev", "Kuznetsov", "Popov", "Vasiliev",
        "Pavlov", "Semenov", "Golubev", "Vinogradov", "Bogdanov", "Vorobyov", "Fedorov",
        "Mikhailov", "Belyaev", "Tarasov", "Shevchenko", "Kovalenko", "Bondarenko",
        "Tkachenko", "Kravchenko", "Melnyk", "Boyko", "Polishchuk", "Lysenko", "Savchenko",
        "Rudenko", "Dimitrov", "Georgiev", "Stoyanov", "Hristov", "Todorov", "Angelov",
        "Kolev", "Iliev", "Petkov", "Marinov", "Nikolov",
    ),
    "german": (
        "Muller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner", "Becker",
        "Schulz", "Hoffmann", "Schafer", "Koch", "Bauer", "Richter", "Klein", "Wolf",
        "Schroder", "Neumann", "Schwarz", "Zimmermann", "Braun", "Kruger", "Hofmann",
        "Hartmann", "Lange", "Schmitt", "Werner", "Schmitz", "Krause", "Meier", "Lehmann",
        "Schulze", "Kohler", "Herrmann", "Konig", "Walter", "Mayer", "Huber", "Kaiser",
        "Fuchs", "Peters", "Lang", "Scholz", "Moller", "Weiss", "Jung", "Hahn", "Schubert",
        "Vogel", "Friedrich", "Keller", "Gunther", "Frank", "Berger", "Winkler", "Roth",
        "Beck", "Lorenz", "Baumann", "Franke", "Albrecht", "Schuster", "Simon", "Ludwig",
        "Bohm", "Winter", "Kraus", "Martin", "Schumacher", "Kramer", "Vogt", "Stein", "Jager",
        "Otto", "Sommer", "Gross", "Seidel", "Heinrich", "Brandt", "Haas", "Schreiber",
        "Graf", "Schulte", "Dietrich", "Ziegler", "Kuhn", "de Jong", "Jansen", "de Vries",
        "van den Berg", "van Dijk", "Bakker", "Visser", "Smit", "Meijer", "de Boer", "Mulder",
        "de Groot", "Bos", "Vos", "Hendriks", "van Leeuwen", "Dekker", "Brouwer", "de Wit",
        "Dijkstra", "Smits", "de Graaf", "van der Meer", "Kok", "Jacobs", "Vermeulen",
        "van den Heuvel", "van der Veen", "van den Broek", "de Bruin", "de Haan", "Maas",
        "Verhoeven", "Kuiper", "Veenstra", "van der Wal", "Prins", "Blom", "Huisman",
    ),
    "nordic": (
        "Andersen", "Hansen", "Jensen", "Nielsen", "Pedersen", "Christensen", "Larsen",
        "Sorensen", "Rasmussen", "Jorgensen", "Petersen", "Madsen", "Kristensen", "Olsen",
        "Thomsen", "Christiansen", "Poulsen", "Johansen", "Moller", "Mortensen", "Knudsen",
        "Jakobsen", "Jacobsen", "Mikkelsen", "Frederiksen", "Laursen", "Henriksen", "Lund",
        "Schmidt", "Holm", "Kristiansen", "Clausen", "Simonsen", "Svendsen", "Andreassen",
        "Iversen", "Jeppesen", "Mogensen", "Nissen", "Fredriksen", "Berg", "Dahl", "Eriksen",
        "Haugen", "Johnsen", "Karlsen", "Nilsson", "Johansson", "Andersson", "Lindberg",
        "Lindstrom", "Bergstrom", "Svensson", "Gustafsson", "Pettersson", "Jonsson",
        "Jansson", "Hansson", "Bengtsson", "Carlsson", "Eriksson", "Larsson", "Olofsson",
        "Persson", "Sandberg", "Virtanen", "Korhonen", "Makinen", "Nieminen", "Hamalainen",
        "Laine", "Heikkinen", "Koskinen", "Jarvinen", "Lehtonen", "Lehtinen", "Saarinen",
        "Salminen", "Heinonen", "Niemi", "Heikkila", "Kinnunen", "Salonen", "Turunen", "Salo",
        "Laitinen", "Tuominen", "Rantanen", "Karjalainen", "Jokinen", "Mattila", "Savolainen",
        "Lahtinen", "Ahonen", "Ojala", "Leppanen", "Kallio", "Vainio", "Hakala", "Aalto",
        "Jonasson", "Gunnarsson", "Sigurdsson", "Einarsson", "Bjornsson",
    ),
    "anglo": (
        "Smith", "Jones", "Williams", "Brown", "Taylor", "Davies", "Wilson", "Evans",
        "Thomas", "Roberts", "Johnson", "Walker", "Wright", "Robinson", "Thompson", "White",
        "Hughes", "Edwards", "Green", "Hall", "Wood", "Harris", "Lewis", "Martin", "Jackson",
        "Clarke", "Turner", "Hill", "Scott", "Cooper", "Morris", "Ward", "Moore", "Clark",
        "King", "Baker", "Harrison", "Morgan", "Allen", "James", "Phillips", "Mitchell",
        "Bell", "Davis", "Parker", "Price", "Bennett", "Young", "Griffiths", "Kelly", "Murphy",
        "O'Brien", "O'Connor", "O'Neill", "McCarthy", "Doyle", "Walsh", "Byrne", "Ryan",
        "Gallagher", "Kennedy", "Lynch", "Murray", "Quinn", "Reilly", "Fitzgerald", "Brennan",
        "Campbell", "Stewart", "Anderson", "MacDonald", "MacKenzie", "Fraser", "Gibson",
        "Grant", "Gordon", "Henderson", "Johnston", "Kerr", "Marshall", "Maxwell", "McLean",
        "Miller", "Paterson", "Reid", "Ross", "Sinclair", "Sutherland", "Wallace", "Watson",
        "Nguyen", "Lee", "Patel", "Singh", "Kim", "Chen", "Wang", "Rodriguez", "Hernandez",
        "Lopez", "Gonzalez", "Perez", "Sanchez", "Ramirez", "Torres", "Flores", "Rivera",
    ),
    "french": (
        "Martin", "Bernard", "Thomas", "Petit", "Robert", "Richard", "Durand", "Dubois",
        "Moreau", "Laurent", "Simon", "Michel", "Lefebvre", "Leroy", "Roux", "David",
        "Bertrand", "Morel", "Fournier", "Girard", "Bonnet", "Dupont", "Lambert", "Fontaine",
        "Rousseau", "Vincent", "Muller", "Lefevre", "Faure", "Andre", "Mercier", "Blanc",
        "Guerin", "Boyer", "Garnier", "Chevalier", "Francois", "Legrand", "Gauthier", "Garcia",
        "Perrin", "Robin", "Clement", "Morin", "Nicolas", "Henry", "Roussel", "Mathieu",
        "Gautier", "Masson", "Marchand", "Duval", "Denis", "Dumont", "Marie", "Lemaire",
        "Noel", "Meyer", "Dufour", "Meunier", "Brun", "Blanchard", "Giraud", "Joly", "Riviere",
        "Lucas", "Brunet", "Gaillard", "Barbier", "Arnaud", "Martinez", "Gerard", "Roche",
        "Renard", "Schmitt", "Roy", "Leroux", "Colin", "Vidal", "Caron", "Picard", "Roger",
        "Fabre", "Aubert", "Lemoine", "Renaud", "Dumas", "Lacroix", "Olivier", "Philippe",
        "Bourgeois", "Pierre", "Benoit", "Rey", "Leclerc", "Payet", "Rolland", "Leclercq",
        "Guillaume", "Lecomte", "Lopez", "Jean", "Dupuy", "Guillot", "Hubert", "Carpentier",
        "Sanchez", "Dupuis", "Moulin", "Louis", "Deschamps", "Huet", "Vasseur", "Perez",
        "Boucher", "Fleury", "Royer", "Klein", "Jacquet", "Adam", "Paris", "Poirier", "Marty",
        "Aubry", "Guyot", "Carre", "Charles", "Renault", "Charpentier", "Menard", "Maillard",
        "Baron", "Bertin", "Bailly", "Herve", "Schneider", "Fernandez", "Collet", "Leger",
        "Bouvier", "Julien", "Prevost", "Millet", "Perrot", "Cousin", "Germain", "Breton",
        "Besson", "Langlois",
    ),
    "italian": (
        "Rossi", "Russo", "Ferrari", "Esposito", "Bianchi", "Romano", "Colombo", "Ricci",
        "Marino", "Greco", "Bruno", "Gallo", "Conti", "De Luca", "Mancini", "Costa",
        "Giordano", "Rizzo", "Lombardi", "Moretti", "Barbieri", "Fontana", "Santoro",
        "Mariani", "Rinaldi", "Caruso", "Ferrara", "Galli", "Martini", "Leone", "Longo",
        "Gentile", "Martinelli", "Vitale", "Lombardo", "Serra", "Coppola", "De Santis",
        "D'Angelo", "Marchetti", "Parisi", "Villa", "Conte", "Ferraro", "Ferri", "Fabbri",
        "Bianco", "Marini", "Grasso", "Valentini", "Messina", "Sala", "De Angelis", "Gatti",
        "Pellegrini", "Palumbo", "Sanna", "Farina", "Rizzi", "Monti", "Cattaneo", "Morelli",
        "Amato", "Silvestri", "Mazza", "Testa", "Grassi", "Pellegrino", "Carbone", "Giuliani",
        "Benedetti", "Barone", "Rossetti", "Caputo", "Montanari", "Guerra", "Palmieri",
        "Bernardi", "Martino", "Fiore", "De Rosa", "Ferretti", "Bellini", "Basile", "Riva",
        "Donati", "Piras", "Vitali", "Battaglia", "Sartori", "Neri", "Costantini", "Milani",
        "Pagano", "Ruggiero", "Sorrentino", "D'Amico", "Orlando", "Damico", "Bianchini",
        "Barba",
    ),
    "spanish": (
        "Garcia", "Rodriguez", "Gonzalez", "Fernandez", "Lopez", "Martinez", "Sanchez",
        "Perez", "Gomez", "Martin", "Jimenez", "Ruiz", "Hernandez", "Diaz", "Moreno",
        "Munoz", "Alvarez", "Romero", "Alonso", "Gutierrez", "Navarro", "Torres",
        "Dominguez", "Vazquez", "Ramos", "Gil", "Ramirez", "Serrano", "Blanco", "Molina",
        "Morales", "Suarez", "Ortega", "Delgado", "Castro", "Ortiz", "Rubio", "Marin", "Sanz",
        "Iglesias", "Medina", "Garrido", "Cortes", "Castillo", "Santos", "Lozano", "Guerrero",
        "Cano", "Prieto", "Mendez", "Cruz", "Calvo", "Gallego", "Vidal", "Leon", "Herrera",
        "Marquez", "Pena", "Flores", "Cabrera", "Campos", "Vega", "Fuentes", "Carrasco",
        "Diez", "Caballero", "Nieto", "Reyes", "Aguilar", "Pascual", "Herrero", "Montero",
        "Lorenzo", "Hidalgo", "Gimenez", "Ibanez", "Santiago", "Benitez", "Vargas", "Mora",
        "Vicente", "Arias", "Carmona", "Crespo", "Roman", "Pastor", "Soto", "Velasco",
        "Saez", "Parra", "Rivas", "Bravo", "Merino", "Del Rio", "Cordero", "Bermejo",
        "Cuadrado", "Escudero", "Garzon", "Luna", "Moya", "Otero", "Rueda", "Soler", "Trujillo",
    ),
    "portuguese": (
        "Silva", "Santos", "Ferreira", "Pereira", "Oliveira", "Costa", "Rodrigues", "Martins",
        "Jesus", "Sousa", "Fernandes", "Goncalves", "Gomes", "Lopes", "Marques", "Alves",
        "Almeida", "Ribeiro", "Pinto", "Carvalho", "Teixeira", "Moreira", "Correia", "Mendes",
        "Nunes", "Soares", "Vieira", "Monteiro", "Cardoso", "Rocha", "Neves", "Coelho",
        "Cruz", "Cunha", "Pires", "Ramos", "Reis", "Simoes", "Antunes", "Matos", "Fonseca",
        "Machado", "Araujo", "Barbosa", "Tavares", "Campos", "Cavalcanti", "Dias", "Duarte",
        "Freitas", "Guimaraes", "Lima", "Macedo", "Magalhaes", "Maia", "Melo", "Moraes",
        "Nascimento", "Nogueira", "Peixoto", "Queiroz", "Rangel", "Resende", "Sampaio",
        "Santana", "Serra", "Siqueira", "Vargas", "Vasconcelos", "Vaz", "Viana", "Xavier",
        "Bastos", "Batista", "Bezerra", "Braga", "Brandao", "Cabral", "Chaves", "Farias",
        "Furtado", "Leal", "Leite", "Lobo", "Moura", "Padilha", "Paiva", "Prado", "Pinheiro",
        "Sales", "Teles", "Vale", "Vilela", "Andrade", "Azevedo", "Barros", "Brito", "Castro",
    ),
    "latam": (
        "Garcia", "Rodriguez", "Gonzalez", "Fernandez", "Lopez", "Martinez", "Sanchez",
        "Perez", "Gomez", "Martin", "Jimenez", "Ruiz", "Hernandez", "Diaz", "Moreno",
        "Munoz", "Alvarez", "Romero", "Alonso", "Gutierrez", "Navarro", "Torres",
        "Dominguez", "Vazquez", "Ramos", "Gil", "Ramirez", "Serrano", "Blanco", "Molina",
        "Morales", "Suarez", "Ortega", "Delgado", "Castro", "Ortiz", "Rubio", "Marin", "Sanz",
        "Iglesias", "Medina", "Garrido", "Cortes", "Castillo", "Santos", "Lozano", "Guerrero",
        "Cano", "Prieto", "Mendez", "Cruz", "Calvo", "Gallego", "Vidal", "Leon", "Herrera",
        "Marquez", "Pena", "Flores", "Cabrera", "Campos", "Vega", "Fuentes", "Carrasco",
        "Diez", "Caballero", "Nieto", "Reyes", "Aguilar", "Pascual", "Herrero", "Montero",
        "Lorenzo", "Hidalgo", "Gimenez", "Ibanez", "Santiago", "Benitez", "Vargas", "Mora",
        "Vicente", "Arias", "Carmona", "Crespo", "Roman", "Pastor", "Soto", "Velasco",
        "Acosta", "Aguirre", "Alvarado", "Bustos", "Caceres", "Cardozo", "Cordero", "Espinoza",
        "Figueroa", "Godoy", "Ibarra", "Lara", "Ledesma", "Maldonado", "Miranda", "Nunez",
        "Orellana", "Paredes", "Peralta", "Pineda", "Quintero", "Rojas", "Salas", "Salazar",
        "Sandoval", "Sosa", "Valdez", "Valencia", "Villalba", "Zambrano", "Zapata", "Cordova",
        "Quispe", "Condori", "Huaman", "Mamani",
    ),
    "turkish": (
        "Yilmaz", "Kaya", "Demir", "Celik", "Sahin", "Yildiz", "Yildirim", "Ozturk", "Aydin",
        "Ozdemir", "Arslan", "Dogan", "Kilic", "Aslan", "Cetin", "Kara", "Koc", "Kurt",
        "Ozkan", "Simsek", "Polat", "Ozcetin", "Erdem", "Gunes", "Bulut", "Aktas", "Tekin",
        "Yalcin", "Ozer", "Tas", "Aksoy", "Bozkurt", "Cakir", "Duman", "Guler", "Korkmaz",
        "Kose", "Onal", "Sari", "Sen", "Turan", "Ucar", "Uzun", "Yavuz", "Yuce", "Bal",
        "Bayraktar", "Coskun", "Duran", "Eren", "Genc", "Karaca", "Keles", "Keskin",
        "Kurtulus", "Peker", "Seker", "Tan", "Toprak", "Ugur", "Unal", "Yaman", "Yesil",
        "Yigit", "Zengin", "Ates", "Avci", "Bircan", "Can", "Dalkiran", "Ergin", "Gul",
        "Isik", "Kalkan", "Kaplan", "Akgun", "Altin", "Arican", "Aydemir", "Balci", "Barut",
        "Bayram", "Bilgin", "Bolat", "Coban", "Colak", "Dere", "Ekinci", "Ersoy", "Gedik",
        "Gurler", "Ince", "Kocak", "Mert", "Oktay", "Ozturk", "Sahin", "Tekin", "Tunc",
    ),
    "arabic": (
        "Haddad", "Khalil", "Hassan", "Saleh", "Youssef", "Mansour", "Nasser", "Farah",
        "Khoury", "Nassar", "Sabbagh", "Kassem", "Hamdan", "Hamid", "Hakim", "Karim", "Aziz",
        "Amin", "Amir", "Benali", "Bouazizi", "Chaabane", "Cherif", "Daoud", "Dib", "Fahmy",
        "Farhat", "Ghanem", "Hajj", "Hamdi", "Hariri", "Hussein", "Jaber", "Jamil", "Karam",
        "Khalidi", "Khatib", "Labib", "Mahfouz", "Majid", "Maloof", "Mansouri", "Masri",
        "Mourad", "Nadir", "Najjar", "Qasim", "Rahal", "Rashid", "Riad", "Saad", "Sabri",
        "Said", "Salem", "Sami", "Sultan", "Taha", "Taleb", "Wahid", "Yassin", "Zaid", "Zaki",
        "Zeroual", "Ziani", "Baccouche", "Belhadj", "Ben Amor", "Ben Salah", "Ben Youssef",
        "Bouaziz", "Bouhaddou", "Chakir", "El Amrani", "El Idrissi", "El Khatib", "Fassi",
        "Hajji", "Idrissi", "Jaziri", "Kabbaj", "Lahlou", "Moutaouakil", "Naciri", "Ouazzani",
        "Rahmani", "Sebti", "Tazi", "Amari", "Barakat", "Darwish", "Fares", "Gaber", "Habib",
        "Hamza", "Ishak", "Kader", "Messaoud", "Rizk", "Selim", "Sharif", "Zayed",
    ),
    "westafrican": (
        "Abara", "Adeyemi", "Afolabi", "Aidoo", "Ake", "Akinyemi", "Amoah", "Asante", "Ateba",
        "Ba", "Bamba", "Banda", "Bello", "Camara", "Chukwu", "Cisse", "Diallo", "Diarra",
        "Diop", "Diouf", "Dosso", "Eze", "Faye", "Garba", "Gueye", "Jallow", "Kaba", "Kamara",
        "Kane", "Keita", "Kone", "Kouame", "Kouassi", "Lawal", "Magassa", "Mahamat", "Maiga",
        "Mensah", "Mohamed", "Moyo", "Mwangi", "Ndiaye", "Ndlovu", "Nkosi", "Nwosu", "Obi",
        "Okafor", "Okoro", "Osei", "Ouedraogo", "Owusu", "Sankara", "Sarr", "Sawadogo",
        "Seck", "Sidibe", "Sow", "Sy", "Tall", "Toure", "Traore", "Yeboah", "Zongo",
        "Adebayo", "Adeyinka", "Agyeman", "Ajayi", "Bakare", "Balogun", "Boateng", "Danquah",
        "Ebo", "Ekwueme", "Gyasi", "Ilori", "Juma", "Kalu", "Kariuki", "Kibet", "Kimani",
        "Lumumba", "Mabika", "Mugisha", "Mutombo", "Nkemdirim", "Ntumba", "Nyarko", "Obeng",
        "Ochieng", "Odinga", "Odongo", "Ofori", "Ogola", "Okonkwo", "Onyango", "Opoku",
        "Otieno", "Quaye", "Sesay", "Tetteh", "Wanyama", "Zulu", "Bwalya", "Chanda", "Chiluba",
        "Kaunda", "Mumba", "Musonda", "Phiri", "Tembo", "Zimba",
    ),
    "eastsafrican": (
        "Abebe", "Banda", "Chanda", "Chiluba", "Dube", "Dlamini", "Juma", "Kabwe", "Kalu",
        "Kaunda", "Khumalo", "Kibet", "Kimani", "Kiprotich", "Koech", "Mabaso", "Mahlangu",
        "Makoni", "Mambo", "Maseko", "Mbeki", "Mbatha", "Mokoena", "Moyo", "Mthembu",
        "Mugisha", "Mumba", "Musonda", "Mutua", "Mwangi", "Ndlovu", "Nene", "Ngcobo",
        "Nkosi", "Nkomo", "Ntuli", "Nyathi", "Odhiambo", "Odinga", "Odongo", "Ogola",
        "Omondi", "Onyango", "Otieno", "Phiri", "Radebe", "Sibanda", "Sithole", "Tembo",
        "Wanjiku", "Wekesa", "Yeboah", "Zulu", "Zuma", "Zvobgo", "Chirwa", "Gondwe",
        "Kamanga", "Mbewe", "Msowoya", "Nkhoma", "Bwalya", "Mwanza", "Ngoma", "Nyirenda",
        "Sakala", "Sinyangwe", "Tembo", "Zimba", "Chikwanda", "Muleya", "Mwiinga", "Njobvu",
        "Soko", "Chileshe", "Kunda", "Mulenga", "Mwewa", "Nkandu", "Simukonda",
    ),
    "japanese": (
        "Sato", "Suzuki", "Takahashi", "Tanaka", "Watanabe", "Ito", "Yamamoto", "Nakamura",
        "Kobayashi", "Kato", "Yoshida", "Yamada", "Sasaki", "Yamaguchi", "Matsumoto",
        "Inoue", "Kimura", "Hayashi", "Shimizu", "Yamazaki", "Mori", "Abe", "Ikeda",
        "Hashimoto", "Ishikawa", "Ogawa", "Goto", "Okada", "Hasegawa", "Murakami", "Kondo",
        "Ishii", "Saito", "Sakamoto", "Endo", "Aoki", "Fujita", "Ohno", "Fukuda", "Ota",
        "Miura", "Fujiwara", "Okamoto", "Matsuda", "Nakagawa", "Nakano", "Harada", "Ono",
        "Tamura", "Takeuchi", "Kaneko", "Wada", "Nakayama", "Ishida", "Ueda", "Nishimura",
        "Kojima", "Shinohara", "Kubo", "Matsui", "Kawasaki", "Noguchi", "Hara", "Kudo",
        "Yokoyama", "Miyazaki", "Miyamoto", "Uchida", "Takagi", "Ando", "Taniguchi",
        "Ohashi", "Maruyama", "Imai", "Takada", "Fujii", "Murata", "Shibata", "Sakai",
        "Kuroda", "Yoshikawa", "Iwasaki", "Maeda", "Fukui",
    ),
    "korean": (
        "Kim", "Lee", "Park", "Choi", "Jung", "Kang", "Cho", "Yoon", "Jang", "Lim", "Han",
        "Oh", "Seo", "Shin", "Kwon", "Hwang", "Ahn", "Song", "Yoo", "Hong", "Jeon", "Ko",
        "Moon", "Yang", "Son", "Baek", "Nam", "Sim", "No", "Ha", "Kwak", "Sung", "Cha", "Joo",
        "Woo", "Koo", "Min", "Ryu", "Na", "Jin", "Pyeon", "Eom", "Byun", "Chae", "Cheon",
        "Goo", "Seok", "Bae", "Ho", "Koo", "Noh", "Yun", "Chun", "Kong", "Hyun", "Yeon",
        "Do", "Bang", "Gong", "Myung", "Ok", "Wi", "Jee", "Kil", "Ma", "Bong", "Tak", "Pyo",
        "Gam", "Gye", "Guk", "Geum", "Namgung", "Seok", "Sun", "Won", "In", "Jang",
    ),
    "chinese": (
        "Wang", "Li", "Zhang", "Liu", "Chen", "Yang", "Huang", "Zhao", "Wu", "Zhou", "Xu",
        "Sun", "Ma", "Zhu", "Hu", "Guo", "He", "Gao", "Lin", "Luo", "Zheng", "Liang", "Xie",
        "Song", "Tang", "Han", "Cao", "Feng", "Deng", "Peng", "Xiao", "Tian", "Dong", "Pan",
        "Yuan", "Cai", "Jiang", "Yu", "Du", "Ye", "Cheng", "Wei", "Su", "Lu", "Ding", "Ren",
        "Shen", "Yao", "Jin", "Fu", "Zhong", "Fang", "Bai", "Zou", "Meng", "Xiong", "Qin",
        "Qiu", "Yin", "Xue", "Yan", "Duan", "Lei", "Hou", "Long", "Shi", "Tao", "Gu", "Mao",
        "Hao", "Gong", "Shao", "Wan", "Qian", "Dai", "Mo", "Kong", "Xiang", "Tang", "Cui",
        "Fan", "Fu", "Gu", "Hong", "Jia", "Kang", "Lu", "Lv", "Pei", "Qu", "Rao", "Shan",
    ),
    "world": (
        "Smith", "Silva", "Santos", "Garcia", "Muller", "Rossi", "Novak", "Ivanov", "Kim",
        "Lee", "Wang", "Li", "Chen", "Tanaka", "Sato", "Hassan", "Ahmed", "Ali", "Okafor",
        "Mensah", "Diallo", "Toure", "Moyo", "Dlamini", "Brown", "Jones", "Taylor", "Wilson",
        "Martin", "Bernard", "Dubois", "Schmidt", "Fischer", "Weber", "Jansen", "Bakker",
        "Larsen", "Hansen", "Nilsson", "Andersson", "Virtanen", "Korhonen", "Kowalski",
        "Nowak", "Horvat", "Kovac", "Petrovic", "Jovanovic", "Popescu", "Ionescu", "Pereira",
        "Ferreira", "Oliveira", "Costa", "Rodriguez", "Fernandez", "Lopez", "Martinez",
        "Gonzalez", "Perez", "Sanchez", "Ramirez", "Torres", "Flores", "Reyes", "Cruz",
        "Mendoza", "Castillo", "Romero", "Vargas", "Rojas", "Yilmaz", "Demir", "Kaya",
        "Khalil", "Haddad", "Nasser", "Saleh", "Yamamoto", "Nakamura", "Kobayashi", "Park",
        "Choi", "Jung", "Kang", "Zhang", "Liu", "Yang", "Huang", "Zhao", "Wu", "Zhou",
    ),
}

REGIONS = tuple(FIRSTS)
MAX_LEN = 30

# full names of famous footballers the lists above could make; a filler never gets one of these
FAMOUS = frozenset({
    "david silva", "thiago silva", "sergio ramos", "thomas muller", "fernando torres",
    "raul gonzalez", "luis suarez", "jose silva", "carlos silva", "michael owen",
    "robert lewandowski", "manuel neuer", "marco reus", "toni kroos", "mario gomez",
    "diego forlan", "hugo sanchez", "javier hernandez", "andres iniesta", "iker casillas",
    "david villa", "rui costa", "juan roman", "gabriel batistuta", "sergio aguero",
    "james rodriguez", "alexis sanchez", "mohamed salah", "samuel etoo", "yaya toure",
    "michael essien", "george weah", "abedi pele", "harry kane", "wayne rooney",
    "steven gerrard", "frank lampard", "alan shearer", "rio ferdinand", "zlatan ibrahimovic",
    "christian eriksen", "henrik larsson", "kevin de bruyne", "virgil van dijk",
    "erling haaland", "martin odegaard", "robert lewandowski", "pavel nedved", "petr cech",
    "tomas rosicky", "andriy shevchenko", "jan oblak", "edin dzeko", "miralem pjanic",
})

FILLER_NAME = re.compile(r"^FL P\d+$")

# the letters NFKD leaves whole, that one database folds to plain Latin anyway (as lbplayers.FOLD)
FOLD = str.maketrans({"\u0142": "l", "\u0141": "l", "\u00f8": "o", "\u00d8": "o",
                      "\u0111": "d", "\u0110": "d", "\u00e6": "ae", "\u00c6": "ae",
                      "\u0153": "oe", "\u0152": "oe", "\u0131": "i", "\u00df": "ss",
                      "\u00fe": "th", "\u00de": "th", "\u00f0": "d", "\u00d0": "d",
                      "\u0127": "h", "\u0126": "h", "\u0140": "l", "\u013f": "l"})


def key(name):
    """a name as it is compared: stripped, casefolded, accents and runs of spaces removed"""
    s = unicodedata.normalize("NFKD", name.casefold()).translate(FOLD)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", s.strip())


def is_placeholder(name):
    """True for a name mkplayers.py left on a filler: "FL P00001", or no name at all"""
    s = (name or "").strip()
    return not s or bool(FILLER_NAME.match(s))


def _clean(name):
    """`name` as the game can draw it and within the record's 30 characters, or None"""
    text = pesdb.game_text(name.strip())
    if not text or len(text) > MAX_LEN or " " not in text:
        return None
    if not all(pesdb.font_has(ch) for ch in text):
        return None                      # game_text kept a letter the fonts do not have
    if key(text) in FAMOUS:
        return None
    return text


def _build_pool(region):
    seen, out = set(), []
    for first in FIRSTS[region]:
        for last in LASTS[region]:
            name = _clean(first + " " + last)
            if name is None:
                continue
            k = key(name)
            if k in seen:
                continue
            seen.add(k)
            out.append(name)
    return tuple(out)


POOLS = {r: _build_pool(r) for r in REGIONS}


def _ext_count(region):
    return len(FIRSTS[region]) * len(LASTS[region]) * len(LASTS[region])


def _extended(region, pos):
    """the pos-th "First Surname Surname" of a region, or None when it is no good"""
    nl = len(LASTS[region])
    first = FIRSTS[region][pos // (nl * nl)]
    rest = pos % (nl * nl)
    one, two = LASTS[region][rest // nl], LASTS[region][rest % nl]
    if one == two:
        return None
    return _clean("%s %s %s" % (first, one, two))


def _mix(n):
    """a stable 32-bit mix of an integer (Python's hash() is randomized per process)"""
    x = (int(n) + 0x9e3779b9) & 0xffffffff
    x = ((x ^ (x >> 16)) * 0x85ebca6b) & 0xffffffff
    x = ((x ^ (x >> 13)) * 0xc2b2ae35) & 0xffffffff
    return (x ^ (x >> 16)) & 0xffffffff


def _pool_candidates(pid, region):
    """the region's core names in a probe order, then its two-surname names"""
    pool = POOLS[region]
    if pool:
        start = _mix(pid) % len(pool)
        for k in range(len(pool)):
            yield pool[(start + k) % len(pool)]
    total = _ext_count(region)
    if total:
        start = _mix(int(pid) ^ 0xa5a5a5a5) % total
        for k in range(total):
            name = _extended(region, (start + k) % total)
            if name is not None:
                yield name


def candidates(pid, region="world"):
    """the name of `pid` in `region` and then every other name, in a deterministic probe order"""
    region = region if region in POOLS else "world"
    yield from _pool_candidates(pid, region)
    if region != "world":
        yield from _pool_candidates(pid, "world")    # no region pool is exhausted in a real world


def name_for(pid, region="world"):
    """the name a filler with this player id and this region gets when nothing is in its way"""
    return next(candidates(pid, region))


# ---- the country a Nationality value stands for -------------------------------------------------
# Country.bin's English names (mkflags.countries, the column at 288) mapped to a region. The
# keys are normalized with _norm; anything not here gets the world pool.

COUNTRY_REGION = {
    # Ex-Yugoslav
    "croatia": "exyu", "serbia": "exyu", "bosnia and herzegovina": "exyu", "bosnia": "exyu",
    "slovenia": "exyu", "montenegro": "exyu", "north macedonia": "exyu", "macedonia": "exyu",
    "yugoslavia": "exyu",
    # other Slavic
    "poland": "slavic", "czechia": "slavic", "czech republic": "slavic", "slovakia": "slavic",
    "russia": "slavic", "ukraine": "slavic", "bulgaria": "slavic", "belarus": "slavic",
    "moldova": "slavic",
    # German, Dutch, Austrian, Swiss
    "germany": "german", "netherlands": "german", "holland": "german", "austria": "german",
    "switzerland": "german", "luxembourg": "german", "liechtenstein": "german",
    # Nordic
    "norway": "nordic", "sweden": "nordic", "denmark": "nordic", "finland": "nordic",
    "iceland": "nordic", "faroe islands": "nordic", "greenland": "nordic",
    # English/Irish/Scottish/Welsh/US/Australian
    "england": "anglo", "ireland": "anglo", "republic of ireland": "anglo",
    "northern ireland": "anglo", "scotland": "anglo", "wales": "anglo",
    "united kingdom": "anglo", "great britain": "anglo", "usa": "anglo", "us": "anglo",
    "united states": "anglo", "united states of america": "anglo", "america": "anglo",
    "australia": "anglo", "new zealand": "anglo", "canada": "anglo",
    # French/Belgian
    "france": "french", "belgium": "french", "monaco": "french",
    # Italian
    "italy": "italian", "san marino": "italian",
    # Spanish
    "spain": "spanish", "andorra": "spanish",
    # Portuguese/Brazilian
    "portugal": "portuguese", "brazil": "portuguese", "cabo verde": "portuguese",
    "cape verde": "portuguese", "angola": "portuguese", "mozambique": "portuguese",
    "guinea bissau": "portuguese", "sao tome and principe": "portuguese",
    "timor leste": "portuguese",
    # Spanish-speaking Latin America
    "mexico": "latam", "argentina": "latam", "colombia": "latam", "chile": "latam",
    "peru": "latam", "ecuador": "latam", "bolivia": "latam", "venezuela": "latam",
    "uruguay": "latam", "paraguay": "latam", "costa rica": "latam", "panama": "latam",
    "honduras": "latam", "guatemala": "latam", "el salvador": "latam", "nicaragua": "latam",
    "cuba": "latam", "dominican republic": "latam", "puerto rico": "latam",
    # Turkish
    "turkey": "turkish", "turkiye": "turkish",
    # Arabic: North Africa and the Middle East
    "algeria": "arabic", "morocco": "arabic", "tunisia": "arabic", "libya": "arabic",
    "egypt": "arabic", "sudan": "arabic", "mauritania": "arabic", "saudi arabia": "arabic",
    "united arab emirates": "arabic", "uae": "arabic", "qatar": "arabic", "kuwait": "arabic",
    "bahrain": "arabic", "oman": "arabic", "yemen": "arabic", "jordan": "arabic",
    "lebanon": "arabic", "syria": "arabic", "iraq": "arabic", "palestine": "arabic",
    # West and Central Africa
    "nigeria": "westafrican", "ghana": "westafrican", "senegal": "westafrican",
    "mali": "westafrican", "guinea": "westafrican", "sierra leone": "westafrican",
    "liberia": "westafrican", "ivory coast": "westafrican", "cote divoire": "westafrican",
    "burkina faso": "westafrican", "benin": "westafrican", "togo": "westafrican",
    "niger": "westafrican", "cameroon": "westafrican", "chad": "westafrican",
    "central african republic": "westafrican", "gabon": "westafrican", "congo": "westafrican",
    "republic of the congo": "westafrican", "democratic republic of the congo": "westafrican",
    "drc": "westafrican", "gambia": "westafrican",
    # East and Southern Africa
    "ethiopia": "eastsafrican", "eritrea": "eastsafrican", "somalia": "eastsafrican",
    "kenya": "eastsafrican", "uganda": "eastsafrican", "tanzania": "eastsafrican",
    "rwanda": "eastsafrican", "burundi": "eastsafrican", "south sudan": "eastsafrican",
    "south africa": "eastsafrican", "zimbabwe": "eastsafrican", "zambia": "eastsafrican",
    "malawi": "eastsafrican", "botswana": "eastsafrican", "namibia": "eastsafrican",
    "lesotho": "eastsafrican", "eswatini": "eastsafrican", "swaziland": "eastsafrican",
    "madagascar": "eastsafrican", "mauritius": "eastsafrican", "comoros": "eastsafrican",
    "seychelles": "eastsafrican", "djibouti": "eastsafrican",
    # Asia
    "japan": "japanese", "south korea": "korean", "korea republic": "korean",
    "north korea": "korean", "korea dpr": "korean", "china": "chinese",
    "chinese taipei": "chinese", "taiwan": "chinese", "hong kong": "chinese",
    "macau": "chinese", "macao": "chinese", "singapore": "chinese",
    # Country.bin's own spellings the names above miss (FL 2027 tables, checked 25.11.2026)
    "republic of korea": "korean", "congo dr": "westafrican", "central african rep.": "westafrican",
    "equatorial guinea": "westafrican", "haiti": "french", "new caledonia": "french",
    "tahiti": "french", "suriname": "german", "curacao": "german", "aruba": "german",
    "jamaica": "anglo", "trinidad and tobago": "anglo", "bahamas": "anglo", "barbados": "anglo",
    "bermuda": "anglo", "cayman islands": "anglo", "british virgin islands": "anglo",
    "us virgin islands": "anglo", "turks and caicos is.": "anglo", "anguilla": "anglo",
    "antigua and barbuda": "anglo", "dominica": "anglo", "grenada": "anglo",
    "saint kitts and nevis": "anglo", "saint lucia": "anglo", "st vincent & grenadines": "anglo",
    "montserrat": "anglo", "belize": "anglo", "guyana": "anglo", "gibraltar": "anglo",
    "guam": "anglo", "american samoa": "anglo", "malta": "italian",
    "kazakhstan": "slavic", "kyrgyzstan": "slavic", "tajikistan": "slavic",
    "turkmenistan": "slavic", "uzbekistan": "slavic", "azerbaijan": "turkish",
}


def _norm(name):
    s = key(name or "").replace("'", "").replace("-", " ")
    return re.sub(r"\s+", " ", s).strip()


def region_of(country):
    """the region a country's English name belongs to, "world" for anything unknown"""
    return COUNTRY_REGION.get(_norm(country), "world")


def country_regions(base):
    """{Country.bin id: region} of the game's countries, for a player's Nationality value.

    Country.bin is read the way mkflags reads it (the English name is the column at 288).
    When it cannot be read the map is empty and every filler gets a name from the world pool;
    a Build must not stop because a flag table is missing.
    """
    try:
        import mkflags
        cty = mkflags.countries(mkflags.table("Country", [base]))
    except (SystemExit, OSError, ValueError, AssertionError, ImportError):
        return {}
    out = {}
    for fid, (en, _names) in cty.items():
        if en:
            out[int(fid)] = region_of(en)
    return out
