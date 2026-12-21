from backend.engine import Cinema
def check(c):
    cases=[
      ('Ai có PageRank cao nhất?',('Netflix', 'Hạng gốc 1')),
      ('So sánh Leiden và Louvain',('249','227','0.803154','0.775174')),
      ('Có bao nhiêu cộng đồng Leiden?',('249',)),
      ('Netflix thuộc cộng đồng nào và có bao nhiêu thành viên?',('Leiden 4','633')),
      ('Ai là hạt nhân của cộng đồng 4?',('Netflix','69')),
      ('Ai là đạo diễn Beast Mỹ?',('Baltasar Kormákur',)),
      ('Nối Ngô Thanh Vân với Dhanush',('3 diễn viên trung gian','4 phim')),
      ('Ngô Thanh Vân và Gemma Chan đóng chung phim gì?',('The Creator',)),
      ('PageRank của RDJ',('Robert Downey Jr','0.00005031'))]
    for q,expected in cases:
        result=c.ask(q)
        assert all(v in result['answer'] for v in expected),(q,result['answer'])
    print('Extended 9/9')
if __name__=='__main__':check(Cinema())
