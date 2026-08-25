# TIET 4 - HOAT DONG CAU LAC BO

## Pham vi

Tiet 4 hoan thanh 10 task bat buoc trong bang yeu cau. Hai task Comment va
Attachment la khong bat buoc nen chua trien khai.

## Ma tran quyen

| Nguoi dung | Tao/Xem | Cap nhat | Xoa |
|---|---|---|---|
| OWNER | Co | Tat ca truong | Co |
| MEMBER duoc giao viec | Co | Chi status | Khong |
| MEMBER thuong | Co | Khong | Khong |
| Nguoi ngoai cau lac bo | Khong | Khong | Khong |

Cac truong hop khong du quyen tra 403. Assignee phai la thanh vien dang hoat
dong trong cau lac bo.

## Vi tri tung task

1. Tao hoat dong: POST /clubs/{club_id}/activities
   Router activities.py, ham create_activity. Schema activity.py, ActivityCreate.
2. Danh sach: GET /clubs/{club_id}/activities
   Ham list_activities luon loc theo club_id nen khong lo du lieu CLB khac.
3. Chi tiet: GET /activities/{activity_id}
   Ham get_activity va require_club_member kiem tra thanh vien.
4. Cap nhat: PATCH /activities/{activity_id}
   Ham update_activity dung model_dump(exclude_unset=True), chi sua truong gui len.
5. Xoa: DELETE /activities/{activity_id}
   Ham delete_activity, chi OWNER duoc xoa, thanh cong tra 204 No Content.
6. Giao viec: service validate_assignee.
   Khong gan nguoi ngoai CLB hoac tai khoan bi vo hieu hoa.
7. Workflow: model activity.py.
   Status TODO/IN_PROGRESS/DONE; priority LOW/MEDIUM/HIGH.
8. Search va filter: status, priority, assignee_id, search; ket hop duoc.
9. Pagination va sort: limit/offset; sort created_at/due_date va asc/desc.
10. Permission matrix: service activities.py.
    Member xem/tao; assignee sua status; owner quan ly toan bo.

## Du lieu demo

Tai khoan mau dung mat khau ChangeMe123!.

- admin@club.example.com: OWNER Cau lac bo Cong nghe.
- member@club.example.com: MEMBER va assignee mau.
- an@club.example.com: MEMBER.

Chay seed:

    .\.venv\Scripts\python.exe -m scripts.seed

Chay API neu cong 8000 bi Windows chan:

    .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001

Mo http://127.0.0.1:8001/docs de demo.
