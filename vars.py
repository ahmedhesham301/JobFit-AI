from lingua import Language

companies_blacklist = [
    # pay for internship companies
    r"\balignerr\b",
    # ai interview, data gathering, ai training, task based
    r"\bUneeq Interns\b",
    r"\bTaskVerse\b",
    r"\bHaystack\b",
    r"\bCrossing Hurdles\b",
    # call center
    r"\bTaskUs\b",
]
allowed_locations = [
    "worldwide",
    "egypt",
    "eg",
    "emea",
    "mena",
    "middle east",
    "africa",
    "cairo",
    "مصر",
    "القاهرة",
    "giza",
    "الجيزة",
    "eg",
    "egy",
]
accepted_languages = [Language.ENGLISH, Language.ARABIC]

description_blockers = [
    # US work authorization
    r"\b(?:legally )?authorized to work .*?\b(?:u\.?s\.?|united states)\b",
    r"\b(?:u\.?s\.?|united states) work authorization\b",
    # Citizenship requirements
    r"\bu\.?s\.? citizenship required\b",
    r"\bmust be (?:a )?u\.?s\.? citizen\b",
    r"\bmust have (?:u\.?s\.?|united states) citizenship\b",
    # # Visa sponsorship
    # r"\b(?:will|does|do) not sponsor\b",
    # r"\bunable to sponsor\b",
    # r"\bno visa sponsorship\b",
    # r"\bvisa sponsorship is not available\b",
    # r"\bnot eligible for visa sponsorship\b",
    # r"\bsponsorship is not available\b",
    # r"\bwithout (?:the )?need for (?:visa )?sponsorship\b",
    # r"\bu\.?s\.? citizenship is required\b",
    # r"\bno sponsorship (?:can|will) be provided\b",
    # r"\bvisa sponsor(?:ship)? is not available\b",
    # r"\bnot eligible for (?:visa|immigration) sponsorship\b",
    # r"\bwithout (?:current or future )?(?:visa )?sponsorship\b",
    # r"\bwe (?:cannot|can't|do not|don't) provide (?:visa )?sponsorship\b",
    # r"\bwe (?:cannot|can't|do not|don't) sponsor\b",
    # r"\b(?:company|employer) does not sponsor\b",
    # Security clearance requirements
    # Security clearance requirements
    r"\b(?:active|required|must have|must possess)\b.{0,100}?\bsecurity clearance\b",
    r"\b(?:active|required|must have|must possess)\b.{0,100}?\b(?:secret|top secret|ts/sci|dod secret)\s+clearance\b",
    r"\b(?:secret|top secret|ts/sci|dod secret)\s+clearance\s+required\b",
    r"\bmust be eligible to obtain(?: and maintain)?\b.{0,100}?\bclearance\b",
    r"\bability to obtain(?: and maintain)?\b.{0,100}?\bclearance\b",
    r"\bmust be able to obtain(?: and maintain)?\b.{0,100}?\bclearance\b",
    r"\bactive\s+(?:secret|top secret|ts/sci|dod secret)\s+clearance\b",
    r"\bts/sci(?: with polygraph)?\b",
    # US-only location restrictions
    r"\b(?:us|u\.s\.|usa)[ -]?only\b",
    r"\bremote\s*[-–—]?\s*(?:us|u\.s\.|usa)\b",
    r"\bremote .*?\b(?:united states only|us only|u\.s\. only|usa only)\b",
    # Experience requirements — hard skip at 5+ years
    r"\b(?:minimum(?: of)?|at least)\s+(?:5|6|7|8|9|10|11|12|13|14|15)\+?\s+years?(?: of)? .*?experience\b",
    r"\b(?:requires?|required|requiring)\s+(?:a )?(?:minimum(?: of)? )?(?:5|6|7|8|9|10|11|12|13|14|15)\+?\s+years?(?: of)? .*?experience\b",
    r"\bmust have\s+(?:at least )?(?:5|6|7|8|9|10|11|12|13|14|15)\+?\s+years?(?: of)? .*?experience\b",
    r"(?<!\bor )(?<!\d-)(?<!\d–)(?<!\d—)(?<!\d - )(?<!\d – )(?<!\d — )"
    r"\b(?:5|6|7|8|9|10|11|12|13|14|15)"
    r"(?:\s*[-–—]\s*\d+)?\+?\s*(?:years?|yrs?)\s+(?:of\s+)?"
    r"(?:\w+\s+){0,4}experience\b",
    r"(?<!\bor )(?<!\d-)(?<!\d–)(?<!\d—)(?<!\d - )(?<!\d – )(?<!\d — )"
    r"\bexperience\s*(?::|of)?\s*(?:at least\s+|minimum(?:\s+of)?\s+)?"
    r"(?:5|6|7|8|9|10|11|12|13|14|15)(?:\s*[-–—]\s*\d+)?\+?\s*(?:years?|yrs?)\b",
    r"(?<!\bor )(?<!\d-)(?<!\d–)(?<!\d—)(?<!\d - )(?<!\d – )(?<!\d — )"
    r"\b(?:5|6|7|8|9|10|11|12|13|14|15)(?:\s*[-–—]\s*\d+)?\+\s*(?:years?|yrs?)\s+in\s+"
    r"(?:software|backend|devops|sre|cloud|platform|system|linux|infrastructure|security|network|engineering)\b",
    r"\b(?:mindestens|min\.?)\s*(?:5|6|7|8|9|10|[1-9]\d)\s+jahre\s+(?:relevante\s+|berufs)?erfahrung\b",
    r"\b(?:mindestens|min\.?)\s*(?:5|6|7|8|9|10|[1-9]\d)[-\s]?jährig\w*\s+(?:berufs)?erfahrung\b",
    # US location restrictions
    r"\bmust (?:currently )?(?:reside|live|be located|be based) in (?:the )?(?:u\.?s\.?|united states)\b",
    r"\bremote(?:\s+(?:position|role))?(?:\s+is)?\s+(?:only\s+)?(?:within|in|from)\s+(?:the\s+)?(?:u\.?s\.?|united states)\b",
    r"\bopen only to (?:candidates|applicants) (?:in|based in|located in) (?:the )?(?:u\.?s\.?|united states)\b",
    # Mandatory German language
    r"\bgerman(?: language)?(?: skills| proficiency)?\s*(?:at\s*)?(?:b2|c1|c2)\b",
    r"\bgerman\s*\(\s*(?:min(?:imum)?\.?\s*)?(?:b2|c1|c2)",
    r"\bgerman\s*:\s*(?:b2|c1|c2)\s+(?:minimum|required)\b",
    r"\bproficiency in german\s*\(\s*(?:min(?:imum)?\.?\s*)?(?:b2|c1|c2)",
    r"\bgerman(?: language)?(?: skills| proficiency)?\s+(?:(?:is|are)\s+)?(?:required|mandatory)\b",
    r"\b(?:german|deutsch)\s*[-:]\s*(?:fluent|native|b2|c1|c2|fließend|fliessend|verhandlungssicher)\b",
    r"\bdeutschkenntnisse\s+(?:mindestens\s+)?(?:auf\s+)?(?:b2|c1|c2)(?:[- ]niveau)?\b",
    r"\b(?:b2|c1|c2)(?:[- ]niveau)?\s+(?:in\s+)?deutsch\b",
    r"\bdeutschkenntnisse\s+auf\s+muttersprachlichem\s+niveau\b",
    r"\bverhandlungssichere?s?\s+deutsch(?:kenntnisse)?\b",
    r"\bverhandlungssicheres\s+deutsch\b",
    # Current student enrollment required
    r"\bcurrently enrolled in\b(?!\s+or\s+(?:a\s+)?recent(?:ly|\s+graduate))",
    r"\bactive enrollment in\b",
    r"\bmust be (?:currently )?enrolled\b",
    r"\bimmatrikuliert\w*\b",
    r"\bimmatrikulationsbescheinigung\b",
    r"\beingeschriebene\w*\s+student\w*\b",
    r"\benrolled student\b",
    r"\bregistered student\b",
    r"\bactive student status\b",
    # # Existing local work authorization required
    # r"\b(?:existing|current)\s+work authori[sz]ation for "
    # r"(?:germany|the eu|eu|european union|dach)\b",
    # r"\bwork authori[sz]ation for "
    # r"(?:germany|the eu|eu|european union|dach)"
    # r"\s+(?:is\s+)?required\b",
    # r"\b(?:valid|unrestricted|valid,\s*unrestricted)\s+work permit for "
    # r"(?:germany|the eu|eu|european union|dach)"
    # r"\s+(?:is\s+)?required\b",
    # r"\bonly consider candidates who have a valid,?\s+unrestricted "
    # r"work permit for (?:the )?(?:eu|european union)\b",
    # r"\b(?:must|need to|required to)\b.{0,25}"
    # r"\b(?:already\s+)?(?:have|hold|possess)\b.{0,30}"
    # r"\b(?:valid\s+)?(?:work permit|work authori[sz]ation|right to work)\b",
    # r"\balready legally authori[sz]ed to work in\b",
    # r"\bvalid authori[sz]ation to live and work in "
    # r"(?:germany|the eu|eu|european union)\b",
    # r"\barbeitserlaubnis für "
    # r"(?:deutschland|die dach-region|dach)\b.{0,25}\berforderlich\b",
    # r"\bgültige arbeitserlaubnis\b.{0,60}" r"\b(?:liegt|liegen)\b.{0,20}\bvor\b",
    # r"\bdeutsch(?:kenntnisse)?\s+in\s+wort\s+und\s+schrift\b",
    # r"\bdeutsch\s+und\s+englisch\s+(?:sehr\s+)?gut\s+in\s+wort\s+und\s+schrift\b",
    # r"\b(?:beherrsch\w*|kommunizier\w*)\s+(?:sicher\s+)?(?:auf\s+)?deutsch\b",
    # r"\bsichere\s+kommunikation\s+auf\s+deutsch\b",
    # # Nationality restrictions
    # r"\bonly\s+(?:saudi|emirati|uae)\s+nationals?\b",
    # r"\b(?:saudi|emirati|uae)\s+nationals?\s+only\b",
    # r"\b(?:saudi|emirati|uae)\s+national(?:ity)?" r"\s+(?:is\s+)?required\b",
    # r"\b(?:open|available)\s+(?:only\s+)?to\s+" r"(?:saudi|emirati|uae)\s+nationals?\b",
    # r"\bonly\s+(?:for\s+)?local\s+" r"(?:uae|saudi|emirati)?\s*nationals?\b",
    # r"\bfamily[- ]book\b.{0,30}\brequired\b",
    # r"\b(?:must be (?:a )?)?national of an eu member state\b",
    # r"\beu nationals?\s+only\b",
    # r"\bunable to offer (?:visa )?sponsorship\b",
    # r"\bwe(?:'re| are) not able to provide (?:visa )?sponsorship\b",
    # r"\b(?:the company|company|employer) "
    # r"(?:is|are) not able to provide (?:visa )?sponsorship\b",
    # r"\bdoes not (?:currently )?have a sponsorship licen[cs]e\b",
    # r"\bwithout (?:company|employer) sponsorship\b",
    # r"\bfamily\s*/\s*university sponsorship is a must\b",
    # r"\beu\s+citizenship\s+(?:is\s+)?required\b",
    # r"\bEU work eligibility required\b",
    # #
    # r"\b(?:gute|sehr\s+gute)\s+deutschkenntnisse\b",
    # r"\bdeutsch\s*\(\s*(?:b2|c1|c2)[- ]?niveau\s*\)",
    # r"\bdeutsch\s+(?:mind\.?|mindestens)\s+verhandlungssicher\b",
    # r"\bkommunizier\w*\s+verhandlungssicher\s+auf\s+deutsch\b",
]

levels_to_skip = [
    r"\blead\b",
    r"\bmanager\b",
    r"\bconsultor\b",
    r"\bconsultant\b",
    r"\bconsulting\b",
    r"\bprincipal\b",
    r"\bprinciple\b",
    r"\bdirector\b",
    r"\bvice president\b",
    r"\bhead of\b",
    r"\bchief\b",
    r"\bdistinguished\b",
    r"\bproduct owner\b",
    r"\bbusiness analyst\b",
    r"\bleader\b",
    r"\bsupervisorr?\b",
    r"\bservice owner\b",
    r"\bplatform owner\b",
    r"\bsnr\b",
    r"\bsection head\b",
    r"\bsubject matter expert\b",
    r"\bsme\b",
]

abbreviations_to_skip = [
    r"\bvp\b",
    r"\bsvp\b",
    r"\bavp\b",
    r"\bcto\b",
    r"\bcio\b",
    r"\bciso\b",
    r"\bcoo\b",
    r"\bceo\b",
    r"\bevp\b",
]

unrelated_tech_to_skip = [
    r"\bwith Disabilities\b",
    # data
    r"\bdata engineer(?:ing)?\b",
    r"\bdata scientist\b",
    r"\bdata developer\b",
    r"\bdata analyst\b",
    r"\bdatabricks\b",
    # ml & ai
    r"\bmachine learning engineer(?:ing)?\b",
    r"\bml engineer(?:ing)?\b",
    r"^(?!.*\b(?:devops|devsecops|sre|platform|infrastructure|cloud|backend|mlops|site reliability)\b).*\bai engineer(?:ing)?\b",
    r"\bArtificial Intelligence Engineer(?:ing)?\b",
    r"\bai researcher\b",
    r"\bmachine learning researcher\b",
    r"\bAI Systems Engineer(?:ing)?\b",
    r"\bllm application engineer(?:ing)?\b",
    r"\bArtificial Intelligence Researcher\b",
    r"\bAI Automation Intern\b",
    r"\bNLP Intern\b",
    r"\bComputer Vision Intern\b",
    r"\bAI & Data Analytics Engineer\b",
    r"\bAI Product Engineer\b",
    r"\bDeep Learning Intern\b",
    r"\bAI/ML Developer Level II\b",
    r"\b(?:instructor|trainer|teacher)\b",
    # frontend, mobile
    r"\bfrontend\b",
    r"\bfront-end\b",
    r"\bfullstack\b",
    r"\bfull stack\b",
    r"\bfull-stack\b",
    r"\bios\b",
    r"\bandroid\b",
    r"\bmobile developer\b",
    r"\bmobile engineer\b",
    # c++
    r"\bC\+\+ Software Engineer\b",
    r"\bC\+\+ Developer\b",
    r"\bC\+\+ Integration Engineer\b",
    # testing
    r"\bqa\b",
    r"\bsdet\b",
    r"\bquality assurance\b",
    r"\btest engineer\b",
    r"\btest automation\b",
    r"\btesting engineer\b",
    r"\bQuality Control\b",
    r"\bverification engineer\b",
    r"\bvalidation engineer\b",
    # etc
    r"\bsalesforce\b",
    r"\bdynamics 365\b",
    r"\bservicenow\b",
    r"\bsap\b",
    r"\boracle fusion\b",
    r"\boracle hcm\b",
    # java
    r"\bjava developer\b",
    r"\bjava software engineer\b",
    r"\bJava Backend Developer\b",
    r"\bdata science\b",
    r"\berp developer\b",
    r"\bmainframe developer\b",
    r"\bios developer\b",
    # Design and client applications
    r"\bui[ /-]?ux\b",
    r"\bui developer\b",
    r"\bux designer\b",
    r"\bweb designer\b",
    r"\bgraphic designer\b",
    r"\bproduct designer\b",
    r"\bdesktop developer\b",
    # Embedded and gaming
    r"\bembedded(?: systems?| software)? engineer\b",
    r"\bfirmware engineer\b",
    r"\bfirmware developer\b",
    r"\bgame developer\b",
    r"\bgame engineer\b",
    # Unrelated development stacks
    r"\bwordpress\b",
    r"\bruby developer\b",
    r"\brails developer\b",
    r"\belixir developer\b",
    # Enterprise and analytics platforms
    r"\bsharepoint\b",
    r"\bpower platform\b",
    r"\bpower bi\b",
    r"\bbi developer\b",
    r"\bbusiness intelligence\b",
    r"\brpa developer\b",
    r"\buipath\b",
    # Hardware
    r"\bhardware engineer\b",
    r"\bhardware developer\b",
    # Make Rust/PHP/.NET filtering title-specific
    r"\brust developer\b",
    r"\brust engineer\b",
    r"\bphp developer\b",
    r"\bphp engineer\b",
    r"(?<!\w)\.net developer\b",
    r"(?<!\w)\.net engineer\b",
    r"\brpa\b",
    r"\brobotic process automation\b",
    r"\bmern stack\b",
    r"\bHPC Engineer\b",
    r"\bdeutschsprachig\w*\b",  # german speaker
    ######
    r"\bScientific Computing Expert — Physical Sciences\b",
    r"\bLow Current Engineer\b",
]

unrelated_non_tech_to_skip = [
    r"\bcivil engineer\b",
    r"\belectrical engineer\b",
    r"\bmechanical engineer\b",
    r"\bstructural engineer\b",
    r"\bpharmacist\b",
    r"\bpharm tech\b",
    r"\bsupply chain\b",
    r"\bpostdoctoral\b",
    r"\bCopywriting\b",
    r"\bsales\b",
    r"\bAccountant\b",
    r"\bcustomer engagements\b",
    r"\bMechanical Design\b",
    r"\btruck\b",
    r"\bMercado\b",
    r"\bvideo editor\b",
    r"\bmanufacturing engineer\b",
    r"\bbusiness development\b",
    r"\bmarketing\b",
    r"\baccount executive\b",
    r"\bcustomer success\b",
    r"\btalent acquisition\b",
    r"\brecruiter\b",
    r"\bhuman resources\b",
    r"\badministrative assistant\b",
    r"\bvirtual assistant\b",
    r"\bexecutive assistant\b",
    r"\bproject coordinator\b",
    r"\bprogram coordinator\b",
    r"\bforklift\b",
    r"\bproduction associate\b",
    r"\bmaintenance technician\b",
    r"\bnurse\b",
    r"\bnursing\b",
    r"\bphysician\b",
    r"\bCustomer Service\b",
    r"\bTeller\b",
    r"\bContent Creator\b",
    r"\bRobotics\b",
    r"\bcivil\b",
    r"\bmechanical\b",
    r"\belectrical\b",
    r"\bbridge design\b",
    r"\bstructural designer\b",
    r"\bsound system\b",
    r"\bplumbing\b",
    r"\bqc engineer\b",
    r"\bcnc\b",
    r"\bhvac\b",
    r"\bbim\b",
    r"\bpavement\b",
    r"\bsolar design\b",
    r"\btechnical office\b",
    r"\bsales engineer\b",
    r"\bpresales engineer\b",
    r"\bfire fighting\b",
    r"\bworkshop engineer\b",
    # Additional construction and physical engineering
    r"\bsite engineer\b",
    r"\bmep engineer\b",
    r"\bmep designer\b",
    r"\barchitectural engineer\b",
    r"\barchitectural designer\b",
    r"\bmarine engineer\b",
    r"\btechnical superintendent\b",
    r"\brailway engineer\b",
    r"\brail engineer\b",
    r"\bcommissioning engineer\b",
    r"\bpackaging engineer\b",
    r"\bquantity surveyor\b",
    r"\bland surveyor\b",
    r"\bgeotechnical engineer\b",
    r"\bpiping engineer\b",
    r"\binstrumentation engineer\b",
    r"\bpetroleum engineer\b",
    r"\bchemical engineer\b",
    r"\bindustrial engineer\b",
    r"\bprocess engineer\b",
    r"\bplanning engineer\b",
    r"\bestimation engineer\b",
    r"\bcost engineer\b",
    r"\bfacilities engineer\b",
    r"\bfire protection\b",
    r"\bsmart[ -]?home\b",
    r"\bknx\b",
    # Support and field roles
    r"\bservice desk\b",
    r"\bfield service engineer\b",
    r"\bcall center\b",
    r"\bsecurity guard\b",
    r"\bcontent writer\b",
    r"\bsocial media\b",
    r"\bquality engineer\b",
    r"\bplant engineer\b",
    r"\binjection molding\b",
    r"\binjection moulding\b",
    r"\bproduct design(?:\s*&\s*innovation)? analyst\b",
    r"\bmigration analyst\b",
    r"\bmanufacturing (?:engineering )?specialist\b",
    r"\bmanufacturing engineering coordinator\b",
    r"\bMaintenance Engineer\b",
    r"\bMechatronics Engineer\b",
    # Manufacturing / physical engineering
    r"\btextile engineer\b",
    r"\bproduction planner\b",
    r"\brolling stock\b",
    r"\bgenerator commissioning\b",
    r"\bwell services\b",
    r"\bWelding Engineer\b",
    r"\bHydrology & Drainage Engineer\b",
    r"\bElectronics Technician\b",
    r"\bSteel Production Engineer\b",
    # Arabic physical-engineering titles
    r"\bمهندس\s+مدن[ىي]\b",
    r"\bمهندس\s+ميكانيكا\b",
    r"\bمهندس\s+كهرباء\b",
    r"\bمهندس\s+إ?نتاج\b",
    r"\bمدير\s+إ?نتاج\b",
    # student
    r"\bworking student\b",
    r"\bwerkstudent(?:in|en)?\b",
    r"\bstudent assistant\b",
    r"\bstudent helper\b",
    r"\bstudent worker\b",
    r"\bstudentische hilfskraft\b",
    r"\bonly\s+(?:saudi|emirati|uae)\s+nationals?\b",
    r"\b(?:saudi|emirati|uae)\s+nationals?\s+only\b",
    r"\b(?:saudi|emirati|uae)\s+national(?:ity)?\s+(?:is\s+)?required\b",
    r"\b(?:open|available)\s+(?:only\s+)?to\s+(?:saudi|emirati|uae)\s+nationals?\b",
    r"\b(?:werkstudent(?:in)?|working student|duales studium|masterarbeit|abschlussarbeit|bachelorarbeit)\b",
    r"\bMachine Operator\b",
    r"\bDigital Designer\b",
    r"\btelemarketing\b",
    r"\bcustomer support\b",
    r"\bcustomer care\b",
    r"\bcontact center\b",
    r"\breceptionist\b",
    r"\btravel advisor\b",
    r"\btravel agent\b",
    r"\bevent organizer\b",
    r"\bservice associate\b",
    r"\bprocurement\b",
    r"\bmaterial planner\b",
    r"\bwarehouse storekeeper\b",
    r"\bfood service\b",
    r"\bfinancial analyst\b",
    r"\bcorporate credit\b",
    r"\btalent scientist\b",
    r"\bpeople ops\b",
    r"\bdata entry\b",
    r"\bcad drafter\b",
    r"\beda\s*/\s*cad\b",
    r"\brtl design\b",
    r"\bdft engineer\b",
    r"\bphysical design engineer\b",
    r"\bdigital design engineer\b",
    r"\bfield application engineer\b",
    r"\bfacilities management engineer\b",
    r"\bfacility handover engineer\b",
    r"\bhydrology engineer\b",
    r"\bmaterials engineer\b",
    r"\bproduction planning\b",
    r"\bassembly production\b",
    r"\behs engineer\b",
    r"\bclinical application\b",
    r"\bsignaling technician\b",
    r"\btelecom technician\b",
    r"\bpattern maker\b",
    r"\bchemist\b",
    r"\baerodynamics\b",
    r"\bmathematics expert\b",
    r"\bscada engineer\b",
    r"\bcontrols engineer\b",
    r"\bcentralized control (?:engineer|technician)\b",
    r"\bcommissioning specialist\b",
    r"\bmedia specialist\b",
    r"\bdigital media buyer\b",
    r"\baccount specialist\b",
    r"\bpaving estimator\b",
    r"\basset management engineer\b",
    r"\bfood safety\b",
    r"\butilities operation engineer\b",
    r"\bمدير ادارة الجودة\b",
    r"\bTravel Analyst\b",
]

languages_to_skip = [
    r"\b(?:french|german|dutch|spanish|italian|portuguese|polish|"
    r"czech|swedish|danish|norwegian|finnish)\s*[- ]?"
    r"(?:speaker|speaking)\b",
]

positive_keywords = [
    # =========================
    # Cloud
    # =========================
    r"\baws\b",
    r"\bamazon web services\b",
    r"\bgcp\b",
    r"\bgoogle cloud(?: platform)?\b",
    r"\bazure\b",
    r"\bmicrosoft azure\b",
    r"\bhetzner\b",
    r"\bhetzner cloud\b",
    r"\bdigitalocean\b",
    # =========================
    # Kubernetes / Containers
    # =========================
    r"\bkubernetes\b",
    r"\bk8s\b",
    r"\bdocker\b",
    r"\bcontainers?\b",
    r"\bcontainerization\b",
    r"\bhelm\b",
    r"\beks\b",
    r"\bgke\b",
    r"\baks\b",
    r"\bk3s\b",
    r"\bmicrok8s\b",
    r"\bopenshift\b",
    # =========================
    # Infrastructure as Code
    # =========================
    r"\bterraform\b",
    r"\bansible\b",
    r"\bpulumi\b",
    r"\bcloudformation\b",
    r"\baws cloudformation\b",
    r"\bcrossplane\b",
    r"\bpacker\b",
    # =========================
    # CI/CD
    # =========================
    r"\bgithub actions\b",
    r"\bjenkins\b",
    r"\bgitlab ci\b",
    r"\bgitlab ci\/cd\b",
    r"\bargo ?cd\b",
    r"\bargocd\b",
    r"\bargo workflows?\b",
    r"\bflux ?cd\b",
    r"\bfluxcd\b",
    r"\btekton\b",
    r"\bcircleci\b",
    r"\btravis ci\b",
    r"\bci\/cd\b",
    r"\bcontinuous integration\b",
    r"\bcontinuous delivery\b",
    r"\bcontinuous deployment\b",
    # =========================
    # GitOps
    # =========================
    r"\bgitops\b",
    r"\bargo\b",
    # =========================
    # Observability / Monitoring
    # =========================
    r"\bprometheus\b",
    r"\bgrafana\b",
    r"\bopentelemetry\b",
    r"\bopen telemetry\b",
    r"\bloki\b",
    r"\btempo\b",
    r"\bgrafana alloy\b",
    r"\bdatadog\b",
    r"\bnew relic\b",
    r"\belasticsearch\b",
    r"\belastic stack\b",
    r"\belk\b",
    r"\bmonitoring\b",
    r"\bobservability\b",
    # =========================
    # Linux / Systems
    # =========================
    r"\blinux\b",
    r"\bubuntu\b",
    r"\bdebian\b",
    r"\brhel\b",
    r"\bred hat\b",
    r"\bcentos\b",
    r"\bsystemd\b",
    r"\bbash\b",
    r"\bshell scripting\b",
    r"\boperating systems\b",
    # =========================
    # Networking / Proxies
    # =========================
    r"\bnginx\b",
    r"\bhaproxy\b",
    r"\benvoy\b",
    r"\btraefik\b",
    r"\bload balanc(?:er|ing)\b",
    r"\breverse prox(?:y|ies)\b",
    r"\bdns\b",
    r"\btcp\/ip\b",
    r"\bnetworking\b",
    r"\bnetworks\b",
    # =========================
    # Infrastructure / Platform
    # =========================
    r"\binfrastructure automation\b",
    r"\binfrastructure engineering\b",
    r"\bplatform engineering\b",
    r"\bplatform engineer(?:ing)?\b",
    r"\bcloud engineering\b",
    r"\bcloud infrastructure\b",
    r"\bdeveloper platform\b",
    r"\binternal developer platform\b",
    # =========================
    # DevOps / SRE
    # =========================
    r"\bdevops\b",
    r"\bdevsecops\b",
    r"\bsite reliability\b",
    r"\bsite reliability engineer(?:ing)?\b",
    r"\bsre\b",
    r"\breliability engineering\b",
    r"\bproduction engineering\b",
    # =========================
    # Programming
    # =========================
    # Don't use \bgo\b because "go" is a very common English word
    r"\bgolang\b",
    r"\bpython\b",
    r"\bnode\.?js\b",
    r"\btypescript\b",
    r"\bjava\b",
    # =========================
    # Backend
    # =========================
    r"\bbackend\b",
    r"\bback-end\b",
    r"\brest(?:ful)? api(?:s)?\b",
    r"\bmicroservices?\b",
    r"\bapi development\b",
    r"\bdistributed systems?\b",
    r"\bhigh availability\b",
    r"\bfault toleran(?:t|ce)\b",
    r"\bscalab(?:le|ility)\b",
    # =========================
    # Databases / Caches
    # =========================
    r"\bpostgres(?:ql)?\b",
    r"\bmysql\b",
    r"\bmongodb\b",
    r"\bredis\b",
    r"\bdatabases?\b",
    # =========================
    # Messaging / Streaming
    # =========================
    r"\bkafka\b",
    r"\bapache kafka\b",
    r"\brabbitmq\b",
    r"\bmessage queu(?:e|es|ing)\b",
    r"\bevent[- ]driven\b",
    r"\bevent streaming\b",
    # =========================
    # Security / DevSecOps
    # =========================
    r"\bvault\b",
    r"\bhashicorp vault\b",
    r"\btrivy\b",
    r"\bsonarqube\b",
    r"\bdevsecops\b",
    r"\biam\b",
    r"\bidentity and access management\b",
    r"\bsecrets management\b",
    # =========================
    # Cloud architecture
    # =========================
    r"\bvpc\b",
    r"\bautoscal(?:e|er|ing)\b",
    r"\bauto[- ]scaling\b",
    r"\bserverless\b",
    r"\blambda\b",
    r"\bcloud native\b",
    r"\bcloud-native\b",
    # =========================
    # Operations concepts
    # =========================
    r"\bincident response\b",
    r"\bon[- ]call\b",
    r"\broot cause analysis\b",
    r"\brca\b",
    r"\bdisaster recovery\b",
    r"\bcapacity planning\b",
    r"\bperformance tuning\b",
    #######
    r"\bk6\b",
    r"\bComputer Science\b",
    r"\bInformation Technology\b",
    r"\bInformation Systems\b",
]
blocked_titles_regex = "|".join(
    levels_to_skip
    + abbreviations_to_skip
    + unrelated_tech_to_skip
    + unrelated_non_tech_to_skip
    + languages_to_skip,
).lower()

positive_keywords_regex = "|".join(positive_keywords)

blocked_companies_regex = "|".join(companies_blacklist)

blocked_descriptions_regex = "|".join(description_blockers)
