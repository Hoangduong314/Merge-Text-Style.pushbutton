# -*- coding: utf-8 -*-
from pyrevit import revit, DB, forms, script

doc = revit.doc

def main():
    # 1. Thu thập tất cả các Text Styles (TextNoteType)
    text_types = DB.FilteredElementCollector(doc).OfClass(DB.TextNoteType).ToElements()
    
    if not text_types:
        forms.alert("Không tìm thấy Text Style nào trong dự án.", exitscript=True)

    # 2. Thu thập toàn bộ Text Note thực tế đang có trong dự án để đếm
    all_text_notes = DB.FilteredElementCollector(doc)\
                       .OfClass(DB.TextNote)\
                       .WhereElementIsNotElementType()\
                       .ToElements()

    # Tạo một dictionary để đếm số lượng Text Note cho mỗi Text Style ID
    type_usage_count = {}
    for note in all_text_notes:
        t_id = note.GetTypeId()
        if t_id not in type_usage_count:
            type_usage_count[t_id] = 0
        type_usage_count[t_id] += 1

    # 3. Tạo Dictionary chứa chuỗi hiển thị (Tên + Số lượng) và đối tượng Type
    display_dict = {}
    for t in text_types:
        name_param = t.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM)
        t_name = name_param.AsString() if name_param else "Unknown Style"
        
        if t_name:
            # Lấy số lượng từ dict đếm ở trên (nếu không có thì mặc định là 0)
            count = type_usage_count.get(t.Id, 0)
            # Tạo chuỗi hiển thị dạng: "Tên Style [Số lượng]"
            display_string = "{} [{}]".format(t_name, count)
            display_dict[display_string] = t
            
    # Sắp xếp danh sách hiển thị theo Alphabet
    display_names = sorted(display_dict.keys())

    # 4. UI: Chọn Text Style CHUẨN (Target)
    target_display = forms.SelectFromList.show(
        display_names,
        title="1. Chọn Text Style CHUẨN (Sẽ được giữ lại)",
        multiselect=False
    )
    if not target_display:
        script.exit() # Dừng script nếu người dùng ấn Cancel
        
    target_type = display_dict[target_display]

    # 5. UI: Chọn các Text Style THỪA (Source)
    source_display_names = [name for name in display_names if name != target_display]
    selected_source_displays = forms.SelectFromList.show(
        source_display_names,
        title="2. Chọn các Text Style CẦN XÓA (Sẽ merge vào kiểu chuẩn)",
        multiselect=True
    )
    
    if not selected_source_displays:
        script.exit()

    source_type_ids = [display_dict[name].Id for name in selected_source_displays]

    # 6. Bắt đầu Transaction để thay đổi dữ liệu trong Revit
    changed_count = 0
    deleted_count = 0
    
    with revit.Transaction("Merge Text Styles"):
        # Bước 6.1: Đổi Type cho các Text sử dụng kiểu thừa
        # (Sử dụng lại danh sách all_text_notes đã thu thập ở bước 2 cho tối ưu)
        for note in all_text_notes:
            if note.GetTypeId() in source_type_ids:
                note.ChangeTypeId(target_type.Id)
                changed_count += 1
                
        # Bước 6.2: Xóa (Purge) các Text Style thừa
        for t_id in source_type_ids:
            try:
                doc.Delete(t_id)
                deleted_count += 1
            except Exception as e:
                print("Không thể xóa Text Style ID {}: {}".format(t_id, e))

    # 7. Thông báo kết quả
    # Lấy lại tên gốc (không có con số) để thông báo cho đẹp
    target_name_clean = target_type.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString()
    forms.alert("Thành công!\n\n- Đã chuyển đổi: {} text notes sang kiểu '{}'.\n- Đã xóa: {} text styles thừa."
                .format(changed_count, target_name_clean, deleted_count))

if __name__ == '__main__':
    main()