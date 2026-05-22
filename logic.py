import json
import random
import re

def levenshtein_distance(s1, s2):
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]

class GameEngine:
    def __init__(self, data_path):
        with open(data_path, 'r', encoding='utf-8') as f:
            self.data = json.load(f)
        self.alphabet = "أبتثجحخدذرزسشصضطظعغفقكلمنهوي"
        
    def clean_text(self, text):
        if not text: return ""
        # إزالة الفراغات الزائدة
        text = text.strip()
        # توحيد الهمزات
        text = re.sub(r'[إأآ]', 'ا', text)
        # حذف ال التعريف في البداية
        if text.startswith("ال"):
            text = text[2:]
        # إزالة أي حروف غير عربية
        text = re.sub(r'[^\u0600-\u06FF\s]', '', text)
        return text

    def get_round_setup(self):
        # اختيار حرف عشوائي
        letter = random.choice(list(self.alphabet))
        
        # فحص استباقي للأقسام
        active_categories = []
        basic_cats = self.data['categories']['basic']
        backup_cats = self.data['categories']['backup']
        
        letter_data = self.data['dictionary'].get(letter, {})
        
        for cat in basic_cats:
            if not letter_data.get(cat) or not letter_data.get(cat, []): # التحقق من وجود قائمة غير فارغة
                # استبدال بقسم احتياطي
                replaced = False
                for b_cat in backup_cats:
                    if b_cat not in active_categories and letter_data.get(b_cat) and letter_data.get(b_cat, []):
                        active_categories.append(b_cat)
                        replaced = True
                        break
                if not replaced:
                    # إذا لم يوجد بديل، نتركها (حالة نادرة جداً مع قاموس مكتمل)
                    active_categories.append(cat)
            else:
                active_categories.append(cat)
        
        return letter, active_categories

    def validate_answer(self, letter, category, answer):
        cleaned_answer = self.clean_text(answer)
        
        if not cleaned_answer: 
            return {"is_valid": False, "reason": "إجابة فارغة أو تحتوي على حروف غير عربية.", "cleaned_answer": cleaned_answer}
        
        # التأكد من البدء بحرف الجولة (بعد التنظيف)
        cleaned_letter = self.clean_text(letter)
        if not cleaned_answer.startswith(cleaned_letter):
            return {"is_valid": False, "reason": f"لا تبدأ بحرف الجولة {letter}", "cleaned_answer": cleaned_answer}
            
        valid_words = self.data['dictionary'].get(letter, {}).get(category, [])
        valid_words_cleaned = [self.clean_text(w) for w in valid_words]
        
        # مطابقة مباشرة
        if cleaned_answer in valid_words_cleaned:
            return {"is_valid": True, "reason": "مطابقة مباشرة", "cleaned_answer": cleaned_answer}
            
        # التسامح الذكي (Levenshtein)
        for valid_word in valid_words_cleaned:
            if levenshtein_distance(cleaned_answer, valid_word) <= 1: # خطأ واحد مسموح
                return {"is_valid": True, "reason": "تسامح ذكي (خطأ إملائي بسيط)", "cleaned_answer": cleaned_answer}
                
        return {"is_valid": False, "reason": "كلمة مخترعة وعديمة المعنى.", "cleaned_answer": cleaned_answer}

    def calculate_scores(self, letter, categories, players_answers):
        scores = {p: 0 for p in players_answers}
        detailed_results = {p: {} for p in players_answers}
        
        for cat in categories:
            cat_validations = {}
            for p, answers in players_answers.items():
                ans = answers.get(cat, "")
                validation_result = self.validate_answer(letter, cat, ans)
                cat_validations[p] = validation_result
                detailed_results[p][cat] = {"answer": ans, "validation": validation_result}
            
            # توزيع النقاط للقسم
            for p, validation_result in cat_validations.items():
                if not validation_result["is_valid"]:
                    points = 0
                    detailed_results[p][cat]["points"] = points
                    detailed_results[p][cat]["score_reason"] = validation_result["reason"]
                else:
                    cleaned_ans = validation_result["cleaned_answer"]
                    # فحص التكرار
                    is_repeated = False
                    for other_player, other_validation in cat_validations.items():
                        if other_player != p and other_validation["is_valid"] and other_validation["cleaned_answer"] == cleaned_ans:
                            is_repeated = True
                            break
                    
                    if is_repeated:
                        points = 5
                        detailed_results[p][cat]["score_reason"] = "إجابة صحيحة ولكن مكررة مع لاعب آخر."
                    else:
                        points = 10
                        detailed_results[p][cat]["score_reason"] = "إجابة صحيحة وفريدة."
                
                    scores[p] += points
                    detailed_results[p][cat]["points"] = points
        
        return scores, detailed_results

# محاكاة الجولة
if __name__ == "__main__":
    engine = GameEngine('game_data.json')
    
    # فرض حرف معين لتسهيل الاختبار والتحقق من التبديل الديناميكي
    forced_letter = 'ظ'
    letter = forced_letter
    
    # إعادة حساب الأقسام لهذا الحرف تحديداً لضمان التبديل الديناميكي
    active_categories = []
    basic_cats = engine.data['categories']['basic']
    backup_cats = engine.data['categories']['backup']
    letter_data = engine.data['dictionary'].get(letter, {})

    for cat in basic_cats:
        if not letter_data.get(cat) or not letter_data.get(cat, []):
            replaced = False
            for b_cat in backup_cats:
                if b_cat not in active_categories and letter_data.get(b_cat) and letter_data.get(b_cat, []):
                    active_categories.append(b_cat)
                    replaced = True
                    break
            if not replaced:
                active_categories.append(cat)
        else:
            active_categories.append(cat)
    categories = active_categories

    print(f"--- بداية الجولة ---")
    print(f"الحرف المختار: {letter}")
    print(f"الأقسام الأساسية: {engine.data['categories']['basic']}")
    print(f"الأقسام الاحتياطية: {engine.data['categories']['backup']}")
    print(f"الأقسام النشطة للجولة: {', '.join(categories)}")
    
    players_input = {
        "لاعب 1": {},
        "لاعب 2": {}
    }

    # توليد إجابات لاختبار المنطق
    # لاعب 1: إجابات صحيحة أو بها خطأ إملائي بسيط
    if "اسم" in categories:
        players_input["لاعب 1"]["اسم"] = "ظافر"
    if "حيوان" in categories:
        players_input["لاعب 1"]["حيوان"] = "ظبي"
    if "مهنة" in categories: # هذا القسم يجب أن يظهر بدلاً من نبات أو بلاد
        players_input["لاعب 1"]["مهنة"] = "ظرفاء"
    if "جماد" in categories:
        players_input["لاعب 1"]["جماد"] = "ظرف"
    if "جزء من الجسم" in categories: # هذا القسم يجب أن يظهر بدلاً من نبات أو بلاد
        players_input["لاعب 1"]["جزء من الجسم"] = "ظهر"

    # لاعب 2: إجابات صحيحة، مكررة، خاطئة، أو فارغة
    if "اسم" in categories:
        players_input["لاعب 2"]["اسم"] = "ظريفة"
    if "حيوان" in categories:
        players_input["لاعب 2"]["حيوان"] = "ظبي" # مكرر
    if "مهنة" in categories:
        players_input["لاعب 2"]["مهنة"] = "ظرفا" # تسامح ذكي
    if "جماد" in categories:
        players_input["لاعب 2"]["جماد"] = "ظرف" # مكرر
    if "جزء من الجسم" in categories:
        players_input["لاعب 2"]["جزء من الجسم"] = "ظفر"

    print("\n--- إجابات اللاعبين (المحاكاة) ---")
    for player, answers in players_input.items():
        print(f"{player}: {answers}")

    final_scores, detailed_results = engine.calculate_scores(letter, categories, players_input)
    
    print("\n--- تقرير النتائج النهائية ---")
    for player, score in final_scores.items():
        print(f"\n{player}: {score} نقطة")
        print("  تفاصيل الإجابات:")
        for cat, result in detailed_results[player].items():
            status = "صحيحة" if result["validation"]["is_valid"] else "خاطئة"
            print(f"    - {cat}: ")
            print(f"      الإجابة المدخلة: {result['answer']}")
            print(f"      الإجابة المنظفة: {result['validation']['cleaned_answer']}")
            print(f"      صلاحية الإجابة: {status}")
            print(f"      سبب الصلاحية/الخطأ: {result['validation']['reason']}")
            print(f"      النقاط: {result['points']}")
            print(f"      سبب النقاط: {result['score_reason']}")
