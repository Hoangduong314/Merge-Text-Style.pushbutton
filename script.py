#! python3
# -*- coding: utf-8 -*-

import math
from pyrevit import revit, DB, forms

# --- CẤU HÌNH ---
ANGLE_DEGREE = 45.0
CLOCKWISE = True # True = Cùng chiều kim đồng hồ

# Chuyển đổi độ sang radian (Revit dùng radian)
angle_rad = math.radians(ANGLE_DEGREE)
if CLOCKWISE:
    angle_rad = -angle_rad # Thêm dấu âm để xoay chiều kim đồng hồ

# Lấy các đối tượng đang chọn
selection = revit.get_selection()
if not selection:
    forms.alert("Vui lòng chọn ít nhất một đối tượng!", exitscript=True)

# Hàm tìm tâm của đối tượng
def get_element_center(element):
    try:
        # Trường hợp 1: Đối tượng dạng điểm (Cột, Bàn ghế, Đèn...)
        if hasattr(element.Location, "Point"):
            return element.Location.Point
        
        # Trường hợp 2: Đối tượng dạng đường (Dầm, Tường, Ống nước...)
        elif hasattr(element.Location, "Curve"):
            curve = element.Location.Curve
            # Lấy trung điểm của đường cong (p0 + p1) / 2
            p0 = curve.GetEndPoint(0)
            p1 = curve.GetEndPoint(1)
            return (p0 + p1) / 2.0
            
        # Trường hợp 3: Các đối tượng khác (Sàn, Mái...) -> Dùng BoundingBox
        else:
            bbox = element.get_BoundingBox(None)
            if bbox:
                return (bbox.Min + bbox.Max) / 2.0
    except Exception:
        return None
    return None

# Bắt đầu Transaction
with revit.Transaction("Xoay đối tượng tại tâm"):
    count = 0
    for el in selection:
        # Bỏ qua nếu đối tượng bị Pin (Ghim)
        if el.Pinned:
            print("Bỏ qua đối tượng ID {} vì đang bị Pin.".format(el.Id))
            continue

        # Tìm tâm
        center_point = get_element_center(el)
        
        if center_point:
            # Tạo trục xoay thẳng đứng (Z axis) đi qua tâm đối tượng
            # Line.CreateBound(Điểm bắt đầu, Điểm kết thúc)
            axis_p1 = center_point
            axis_p2 = DB.XYZ(center_point.X, center_point.Y, center_point.Z + 10)
            rotation_axis = DB.Line.CreateBound(axis_p1, axis_p2)
            
            try:
                # Thực hiện xoay
                DB.ElementTransformUtils.RotateElement(revit.doc, el.Id, rotation_axis, angle_rad)
                count += 1
            except Exception as e:
                print("Lỗi khi xoay ID {}: {}".format(el.Id, e))
        else:
            print("Không tìm được tâm cho ID {}".format(el.Id))

    print("Đã xoay thành công {} đối tượng.".format(count))