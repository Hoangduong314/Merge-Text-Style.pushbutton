# -*- coding: utf-8 -*-
from pyrevit import revit, DB, forms, script

# Lấy document hiện tại
doc = revit.doc

def main():
    # 1. Thu thập tất cả các Text Styles (TextNoteType) trong dự án
    text_types = DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType).ToElements()
    
    if not text_types:
        forms.alert("Không tìm thấy Text Style nào trong dự án.", exitscript=True)

    # Tạo một dictionary để dễ dàng gọi Type dựa trên Tên
    type_dict = {t.Name: t for t in text_types}
    type_names = sorted(type_dict.keys())

    # 2. UI: Chọn Text Style CHUẨN (Target)
    target_name = forms.SelectFromList.show(
        type_names,
        title="1. Chọn Text Style CHUẨN (Sẽ được giữ lại)",
        multiselect=False
    )
    if not target_name:
        script.exit() # Dừng script nếu người dùng ấn Cancel
        
    target_type = type_dict[target_name]

    # 3. UI: Chọn các Text Style THỪA (Source)
    # Loại bỏ Text Style chuẩn ra khỏi danh sách chọn thừa
    source_names = [name for name in type_names if name != target_name]
    selected_source_names = forms.SelectFromList.show(
        source_names,
        title="2. Chọn các Text Style CẦN XÓA (Sẽ merge vào kiểu chuẩn)",
        multiselect=True
    )
    
    if not selected_source_names:
        script.exit()

    source_type_ids = [type_dict[name].Id for name in selected_source_names]

    # 4. Bắt đầu Transaction để thay đổi dữ liệu trong Revit
    changed_count = 0
    deleted_count = 0
    
    with revit.Transaction("Merge Text Styles"):
        # Lấy toàn bộ các phần tử Text (TextNote) trong dự án
        all_text_notes = DB.FilteredElementCollector(doc)\
                           .OfClass(DB.TextNote)\
                           .WhereElementIsNotElementType()\
                           .ToElements()
        
        # Bước 4.1: Đổi Type cho các Text sử dụng kiểu thừa
        for note in all_text_notes:
            if note.GetTypeId() in source_type_ids:
                note.ChangeTypeId(target_type.Id)
                changed_count += 1
                
        # Bước 4.2: Xóa (Purge) các Text Style thừa
        for t_id in source_type_ids:
            try:
                doc.Delete(t_id)
                deleted_count += 1
            except Exception as e:
                # Xử lý trường hợp không thể xóa (ví dụ do Revit đang khóa)
                print("Không thể xóa Text Style ID {}: {}".format(t_id, e))

    # 5. Thông báo kết quả
    forms.alert("Thành công!\n\n- Đã chuyển đổi: {} text notes sang kiểu '{}'.\n- Đã xóa: {} text styles thừa."
                .format(changed_count, target_name, deleted_count))

if __name__ == '__main__':
    main()