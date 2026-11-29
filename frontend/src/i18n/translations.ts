/**
 * Supported UI display language codes (`"en"` for English, `"hi"` for Hindi).
 */
export type Language = "en" | "hi";

/**
 * Strongly typed dictionary of localized UI copy for HawaSaathi pages and controls.
 */
export interface TranslationBundle {
  app: {
    name: string;
    tagline: string;
    menuTitle: string;
    changeCity: string;
    refreshData: string;
    aqiLabel: string;
    openMenu: string;
    closeMenu: string;
  };
  nav: {
    landing: string;
    dashboard: string;
    routine: string;
    indoor: string;
    calculator: string;
    assistant: string;
    community: string;
    settings: string;
  };
  common: {
    openDashboard: string;
    planRoutine: string;
    changeCity: string;
    refreshData: string;
    openModule: string;
    retry: string;
    save: string;
    savedLocally: string;
    close: string;
    learnMore: string;
    english: string;
    hindi: string;
  };
  landing: {
    badge: string;
    heroTitlePrefix: string;
    heroTitleHighlight: string;
    heroSubtitle: string;
    selectedCitySnapshot: string;
    estimatedNaqi: string;
    modulesHeading: string;
    modulesSubheading: string;
    indianCrisisHeading: string;
    indianCrisisSubheading: string;
    indiaStatsHeading: string;
    healthImpactHeading: string;
  };
  dashboard: {
    title: string;
    subtitle: string;
    seasonalBannerTitle: string;
    vulnerableTitle: string;
    schoolAdvisoryTitle: string;
    cpcbNoteTitle: string;
    medicalDisclaimerTitle: string;
    pollutantsHeading: string;
    forecastHeading: string;
    adaptRoutine: string;
    askAi: string;
  };
  community: {
    title: string;
    subtitle: string;
    progressLabel: string;
    weeklyChallengesHeading: string;
    festivalPledgesHeading: string;
    benchmarksHeading: string;
    sampleOnly: string;
  };
  settings: {
    title: string;
    subtitle: string;
    languageSectionTitle: string;
    languageSectionDesc: string;
    languageLabel: string;
    locationSectionTitle: string;
    familySectionTitle: string;
    familySectionDesc: string;
    healthConditionsTitle: string;
    healthConditionsDesc: string;
    notificationsTitle: string;
    notificationsDesc: string;
    lifestyleSectionTitle: string;
    backendStatusTitle: string;
  };
}

/**
 * English and Hindi translation dictionaries keyed by `Language`.
 */
export const translations: Record<Language, TranslationBundle> = {
  en: {
    app: {
      name: "HawaSaathi",
      tagline: "Urban Air Quality Companion",
      menuTitle: "HawaSaathi Menu",
      changeCity: "Change City",
      refreshData: "Refresh Data",
      aqiLabel: "AQI",
      openMenu: "Open navigation menu",
      closeMenu: "Close navigation menu",
    },
    nav: {
      landing: "Overview",
      dashboard: "Air Dashboard",
      routine: "AI Routine Planner",
      indoor: "Indoor Air Guide",
      calculator: "Impact Calculator",
      assistant: "AI Companion",
      community: "Community Hub",
      settings: "Preferences",
    },
    common: {
      openDashboard: "Open Air Dashboard",
      planRoutine: "Plan Today's Routine",
      changeCity: "Change City",
      refreshData: "Refresh Data",
      openModule: "Open module",
      retry: "Retry",
      save: "Save",
      savedLocally: "Saved locally in browser",
      close: "Close",
      learnMore: "Learn more",
      english: "English",
      hindi: "हिन्दी (Hindi)",
    },
    landing: {
      badge: "AI-Powered Urban Air Quality Companion for India",
      heroTitlePrefix: "Breathe Smarter. Live Healthier.",
      heroTitleHighlight: "Build a Cleaner Tomorrow.",
      heroSubtitle:
        "HawaSaathi turns real atmospheric air-quality forecasts into clear, practical daily decisions for Indian households—from choosing safer outdoor windows during winter smog to improving indoor air hygiene and cutting daily commute emissions.",
      selectedCitySnapshot: "Selected City Snapshot",
      estimatedNaqi: "Estimated Indian NAQI",
      modulesHeading: "End-to-End Clean Air Workflow",
      modulesSubheading: "Explore every HawaSaathi module built for daily Indian urban conditions.",
      indianCrisisHeading: "Why India Faces Seasonal Air Quality Emergencies",
      indianCrisisSubheading:
        "Understanding the converging autumn and winter pollution drivers across North India and urban corridors.",
      indiaStatsHeading: "India Air Quality Snapshot & Scale",
      healthImpactHeading: "How Severe Air Pollution Affects Daily Health",
    },
    dashboard: {
      title: "Smart Air Quality Dashboard",
      subtitle:
        "Real-time pollutant estimates, Indian NAQI categorization, and 24-hour forecast trends.",
      seasonalBannerTitle: "Seasonal Air Quality Context",
      vulnerableTitle: "Vulnerable Groups Health Advisory",
      schoolAdvisoryTitle: "School & Outdoor Activity Advisory",
      cpcbNoteTitle: "CPCB NAQI & Data Source Note",
      medicalDisclaimerTitle: "Medical & Clinical Disclaimer",
      pollutantsHeading: "Pollutant Breakdown",
      forecastHeading: "24-Hour Air Quality Forecast",
      adaptRoutine: "Adapt Routine",
      askAi: "Ask AI",
    },
    community: {
      title: "Community Action Center",
      subtitle:
        "Weekly sustainability pledges, carpool & transit habits, festival pledges, and waste-burning prevention.",
      progressLabel: "Personal Weekly Progress",
      weeklyChallengesHeading: "Weekly Clean-Air & Sustainability Challenges",
      festivalPledgesHeading: "Festival & Seasonal Clean-Air Pledges",
      benchmarksHeading: "Illustrative Neighborhood Benchmarks",
      sampleOnly: "Sample Scenarios Only",
    },
    settings: {
      title: "Preferences & System Status",
      subtitle:
        "Manage your language, family member profiles, health sensitivities, alert preferences, and Indian city.",
      languageSectionTitle: "Language & Regional Display",
      languageSectionDesc:
        "Switch interface navigation, headings, and common controls between English and Hindi.",
      languageLabel: "App Interface Language",
      locationSectionTitle: "Location & Data Preferences",
      familySectionTitle: "Household & Family Member Profiles",
      familySectionDesc:
        "Tailor advisories for children, senior citizens, pregnant members, or daily outdoor commuters.",
      healthConditionsTitle: "Health Conditions & Sensitivities",
      healthConditionsDesc:
        "Select respiratory or cardiovascular sensitivities for household exposure awareness.",
      notificationsTitle: "Alert & Notification Preferences",
      notificationsDesc:
        "Configure in-app threshold warnings for AQI spikes, school advisories, and festival smog.",
      lifestyleSectionTitle: "Default Lifestyle Profile",
      backendStatusTitle: "Backend & AI Service Status",
    },
  },
  hi: {
    app: {
      name: "हवासाथी (HawaSaathi)",
      tagline: "शहरी वायु गुणवत्ता साथी",
      menuTitle: "हवासाथी मेनू",
      changeCity: "शहर बदलें",
      refreshData: "डेटा रीफ़्रेश करें",
      aqiLabel: "AQI",
      openMenu: "नेविगेशन मेनू खोलें",
      closeMenu: "नेविगेशन मेनू बंद करें",
    },
    nav: {
      landing: "अवलोकन",
      dashboard: "वायु डैशबोर्ड",
      routine: "AI दैनिक योजना",
      indoor: "घर के अंदर की हवा",
      calculator: "प्रभाव कैलकुलेटर",
      assistant: "AI साथी चैट",
      community: "सामुदायिक पहल",
      settings: "प्राथमिकताएं",
    },
    common: {
      openDashboard: "वायु डैशबोर्ड खोलें",
      planRoutine: "आज की दिनचर्या बनाएं",
      changeCity: "शहर बदलें",
      refreshData: "डेटा रीफ़्रेश करें",
      openModule: "मॉड्यूल खोलें",
      retry: "पुनः प्रयास करें",
      save: "सहेजें",
      savedLocally: "ब्राउज़र में स्थानीय रूप से सहेजा गया",
      close: "बंद करें",
      learnMore: "अधिक जानें",
      english: "English (अंग्रेज़ी)",
      hindi: "हिन्दी",
    },
    landing: {
      badge: "भारत के लिए AI-संचालित शहरी वायु गुणवत्ता साथी",
      heroTitlePrefix: "समझदारी से सांस लें। स्वस्थ रहें।",
      heroTitleHighlight: "स्वच्छ कल का निर्माण करें।",
      heroSubtitle:
        "हवासाथी वास्तविक वायु गुणवत्ता पूर्वानुमान को भारतीय परिवारों के लिए सरल दैनिक निर्णयों में बदलता है—सर्दियों के स्मॉग में सुरक्षित बाहर जाने के समय से लेकर घर के अंदर स्वच्छ हवा और यात्रा उत्सर्जन कम करने तक।",
      selectedCitySnapshot: "चयनित शहर की स्थिति",
      estimatedNaqi: "अनुमानित भारतीय NAQI",
      modulesHeading: "संपूर्ण स्वच्छ वायु कार्यप्रणाली",
      modulesSubheading: "भारत की शहरी परिस्थितियों के लिए बने हवासाथी के सभी मॉड्यूल देखें।",
      indianCrisisHeading: "भारत में मौसमी वायु प्रदूषण संकट क्यों बढ़ता है",
      indianCrisisSubheading:
        "उत्तर भारत और प्रमुख शहरी क्षेत्रों में शरद और शीतकालीन स्मॉग के मुख्य कारण।",
      indiaStatsHeading: "भारत वायु गुणवत्ता प्रमुख आँकड़े",
      healthImpactHeading: "गंभीर वायु प्रदूषण का स्वास्थ्य पर प्रभाव",
    },
    dashboard: {
      title: "स्मार्ट वायु गुणवत्ता डैशबोर्ड",
      subtitle:
        "रीयल-टाइम प्रदूषक अनुमान, भारतीय NAQI श्रेणी और 24-घंटे का पूर्वानुमान।",
      seasonalBannerTitle: "मौसमी वायु गुणवत्ता संदर्भ",
      vulnerableTitle: "संवेदनशील समूहों के लिए स्वास्थ्य सलाह",
      schoolAdvisoryTitle: "स्कूल और बाहरी गतिविधि सलाह",
      cpcbNoteTitle: "CPCB NAQI और डेटा स्रोत सूचना",
      medicalDisclaimerTitle: "चिकित्सा अस्वीकरण (Medical Disclaimer)",
      pollutantsHeading: "प्रमुख प्रदूषक विवरण",
      forecastHeading: "24-घंटे का वायु गुणवत्ता पूर्वानुमान",
      adaptRoutine: "दिनचर्या बदलें",
      askAi: "AI से पूछें",
    },
    community: {
      title: "सामुदायिक स्वच्छ वायु केंद्र",
      subtitle:
        "साप्ताहिक हरित संकल्प, कारपूल और सार्वजनिक परिवहन आदतें, तथा कचरा व पटाखा-मुक्त पहल।",
      progressLabel: "साप्ताहिक व्यक्तिगत प्रगति",
      weeklyChallengesHeading: "साप्ताहिक स्वच्छ वायु और सतत जीवन चुनौतियाँ",
      festivalPledgesHeading: "त्योहार और मौसमी स्वच्छ वायु संकल्प",
      benchmarksHeading: "उदाहरण मोहल्ला बेंचमार्क",
      sampleOnly: "केवल उदाहरण परिदृश्य",
    },
    settings: {
      title: "प्राथमिकताएं और सिस्टम स्थिति",
      subtitle:
        "अपनी भाषा, परिवार के सदस्य प्रोफ़ाइल, स्वास्थ्य संवेदनशीलता, अलर्ट और शहर प्रबंधित करें।",
      languageSectionTitle: "भाषा और क्षेत्रीय प्रदर्शन",
      languageSectionDesc:
        "नेविगेशन, मुख्य शीर्षक और सामान्य बटन को अंग्रेज़ी और हिन्दी के बीच बदलें।",
      languageLabel: "ऐप इंटरफ़ेस भाषा",
      locationSectionTitle: "स्थान और डेटा प्राथमिकताएं",
      familySectionTitle: "परिवार और सदस्य प्रोफ़ाइल",
      familySectionDesc:
        "बच्चों, बुजुर्गों, गर्भवती महिलाओं या दैनिक यात्रियों के अनुसार सलाह अनुकूलित करें।",
      healthConditionsTitle: "स्वास्थ्य स्थितियां और संवेदनशीलता",
      healthConditionsDesc:
        "परिवार की वायु-प्रदूषण संवेदनशीलता के लिए संबंधित श्वसन या हृदय स्थितियां चुनें।",
      notificationsTitle: "अलर्ट और सूचना प्राथमिकताएं",
      notificationsDesc:
        "AQI बढ़ने, स्कूल सलाह और त्योहार स्मॉग के लिए इन-ऐप चेतावनी सीमा तय करें।",
      lifestyleSectionTitle: "डिफ़ॉल्ट जीवनशैली प्रोफ़ाइल",
      backendStatusTitle: "बैकएंड और AI सेवा स्थिति",
    },
  },
};
