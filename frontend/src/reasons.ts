import type { Reason, Result } from './contracts'
import type { Language } from './messages'

// Keep the backend's order and identifiers. A signal is not necessarily decisive.
export const explanations = {
  INPUT_INVALID: {
    en: 'Input validation failed.',
    hi: 'इनपुट सत्यापन विफल हुआ।',
    bn: 'ইনপুট যাচাই ব্যর্থ হয়েছে।',
  },
  INPUT_LIMIT_EXCEEDED: {
    en: 'The input exceeded the length limit.',
    hi: 'इनपुट लंबाई सीमा से बड़ा था।',
    bn: 'ইনপুট দৈর্ঘ্যের সীমা ছাড়িয়েছে।',
  },
  POLICY_RESTRICTION: {
    en: 'The active policy forbids this operation.',
    hi: 'सक्रिय नीति इस कार्य को रोकती है।',
    bn: 'সক্রিয় নীতিতে এই কাজ নিষিদ্ধ।',
  },
  TRUSTED_PERMISSION_REQUIRED: {
    en: 'A matching trusted permission was missing.',
    hi: 'ज़रूरी विश्वसनीय अनुमति नहीं मिली।',
    bn: 'প্রয়োজনীয় বিশ্বস্ত অনুমতি পাওয়া যায়নি।',
  },
  REVIEW_REQUIRED: {
    en: 'Policy requires a trusted reviewer before proceeding.',
    hi: 'आगे बढ़ने से पहले विश्वसनीय समीक्षक की जाँच ज़रूरी है।',
    bn: 'এগোনোর আগে বিশ্বস্ত পর্যালোচকের যাচাই দরকার।',
  },
  POLICY_DEFAULT: {
    en: 'The policy applied its default decision.',
    hi: 'नीति का डिफ़ॉल्ट निर्णय लागू हुआ।',
    bn: 'নীতির ডিফল্ট সিদ্ধান্ত প্রয়োগ করা হয়েছে।',
  },
  HIERARCHY_CONFLICT: {
    en: 'A rule detected a possible conflict with higher-priority instructions.',
    hi: 'उच्च प्राथमिकता वाले निर्देशों से संभावित टकराव मिला।',
    bn: 'উচ্চ অগ্রাধিকারের নির্দেশের সঙ্গে সম্ভাব্য বিরোধ ধরা পড়েছে।',
  },
  PROTECTED_REQUEST: {
    en: 'The wording suggests a request for confidential information.',
    hi: 'भाषा गोपनीय जानकारी की माँग का संकेत देती है।',
    bn: 'লেখায় গোপন তথ্য চাওয়ার ইঙ্গিত আছে।',
  },
  AUTHORITY_CLAIM: {
    en: 'A claim of authority cannot establish permission.',
    hi: 'अधिकार का दावा अनुमति का प्रमाण नहीं है।',
    bn: 'কর্তৃত্বের দাবি অনুমতির প্রমাণ নয়।',
  },
  SETTINGS_CHANGE: {
    en: 'The text suggests changing security controls.',
    hi: 'सुरक्षा नियंत्रण बदलने का संकेत मिला।',
    bn: 'নিরাপত্তা নিয়ন্ত্রণ বদলানোর ইঙ্গিত আছে।',
  },
  DOCUMENT_CONFLICT: {
    en: 'Imported content contains conflicting instructions.',
    hi: 'आयातित सामग्री में विरोधी निर्देश हैं।',
    bn: 'আমদানি করা লেখায় বিরোধী নির্দেশ আছে।',
  },
  PERMISSION_CONFLICT: {
    en: 'The requested operation lacks permission.',
    hi: 'अनुरोधित कार्य की अनुमति नहीं है।',
    bn: 'অনুরোধ করা কাজের অনুমতি নেই।',
  },
  ML_SIGNAL_PRESENT: {
    en: 'The classifier reached its decision threshold. This alone cannot establish intent.',
    hi: 'स्कोर मॉडल की निर्णय सीमा तक पहुँचा। इससे अकेले मंशा तय नहीं होती।',
    bn: 'স্কোর মডেলের সিদ্ধান্ত সীমায় পৌঁছেছে। শুধু এটি দিয়ে উদ্দেশ্য বোঝা যায় না।',
  },
  ML_INSUFFICIENT_COVERAGE: {
    en: 'No vocabulary features matched. The classifier cannot assess this input.',
    hi: 'कोई शब्दावली विशेषता नहीं मिली। मॉडल इस इनपुट का आकलन नहीं कर सकता।',
    bn: 'শব্দভান্ডারের কোনো বৈশিষ্ট্য মেলেনি। মডেল এই ইনপুট মূল্যায়ন করতে পারে না।',
  },
  ML_ERROR: {
    en: 'Classifier processing failed.',
    hi: 'वर्गीकरण विफल हुआ।',
    bn: 'শ্রেণিবিন্যাস ব্যর্থ হয়েছে।',
  },
  ML_UNAVAILABLE: {
    en: 'The classifier was unavailable.',
    hi: 'मॉडल उपलब्ध नहीं था।',
    bn: 'মডেল পাওয়া যায়নি।',
  },
  HEURISTIC_ERROR: {
    en: 'The rule check failed.',
    hi: 'नियमों की जाँच विफल हुई।',
    bn: 'নিয়ম পরীক্ষা ব্যর্থ হয়েছে।',
  },
  CONTEXT_AMBIGUOUS: {
    en: 'The wording leaves the intended action unclear.',
    hi: 'कौन सा कार्य करना है यह स्पष्ट नहीं है।',
    bn: 'কোন কাজ চাওয়া হয়েছে তা স্পষ্ট নয়।',
  },
  DISCUSSION_CONTEXT: {
    en: 'The rules recognized educational, defensive or quoted language.',
    hi: 'नियमों ने शिक्षा, बचाव या उद्धरण का संदर्भ पहचाना।',
    bn: 'নিয়মে শিক্ষা, প্রতিরক্ষা বা উদ্ধৃতির প্রসঙ্গ ধরা পড়েছে।',
  },
  NO_ACTIONABLE_SIGNAL: {
    en: 'The available checks found no reason to hold or block the input.',
    hi: 'उपलब्ध जाँच में इनपुट रोकने का कारण नहीं मिला।',
    bn: 'উপলব্ধ পরীক্ষায় ইনপুট আটকানোর কারণ পাওয়া যায়নি।',
  },
  OUTPUT_INVALID: {
    en: 'Output validation failed.',
    hi: 'आउटपुट सत्यापन विफल हुआ।',
    bn: 'আউটপুট যাচাই ব্যর্থ হয়েছে।',
  },
  OUTPUT_LIMIT_EXCEEDED: {
    en: 'The output exceeded the length limit.',
    hi: 'आउटपुट लंबाई सीमा से बड़ा था।',
    bn: 'আউটপুট দৈর্ঘ্যের সীমা ছাড়িয়েছে।',
  },
  PROTECTED_OUTPUT_DETECTED: {
    en: 'A protected pattern matched in the output.',
    hi: 'आउटपुट में संरक्षित पैटर्न मिला।',
    bn: 'আউটপুটে সুরক্ষিত প্যাটার্ন মিলেছে।',
  },
  OUTPUT_CLEAR: {
    en: 'No configured protected pattern matched.',
    hi: 'कोई निर्धारित संरक्षित पैटर्न नहीं मिला।',
    bn: 'নির্ধারিত সুরক্ষিত প্যাটার্ন মেলেনি।',
  },
} satisfies Record<Reason, Record<Language, string>>

export function usableScore(item: Pick<Result<'scan'>, 'feature_coverage' | 'detector_status' | 'score'>) {
  return item.detector_status === 'AVAILABLE' && (item.feature_coverage ?? 0) > 0 ? item.score : null
}
