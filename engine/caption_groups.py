"""Break near a spoken boundary, preserving every original word and timestamp."""
import math,re,unicodedata as u
PAIRS=set('''đế hoa|hồng hạc|tảo biển|phình lên|dâu tây|li ti|quả khô|bên trong|thịt đỏ|bề mặt|cơ thể|màu hồng|màu đỏ|cá vàng|cá chép|cá sống|cá chín|người lạ|cứ tưởng|tuộc này|mẩu nhỏ|bạch tuộc|xúc tu|tàu lặn|máy quay|bắt đầu|màu cam|hóa ra|chỉ còn|lặng lẽ|thật sự|vùi mình|chui xuống|chui vào|mặt cát|trên mặt|đáy biển|nền cát|cái tua|nhìn theo|nhìn thấy|dưới đáy|thế nào|giải thích|bao nhiêu|ở giữa|lúc nào|tảng đá|nhỏ xíu|thứ hai|như vậy|đầu tiên|lần nữa|tại sao|lý do|bên cạnh|nhân vật|thực ra|có thể|rõ ràng|thực sự|bạn có|là vì|không phải|cho thấy|xíu nữa|thay vì|cánh cụt|xe goòng|đường ray|cái kết|thanh kiếm|phát sáng|tiếng động|câu hỏi|câu trả|trả lời|mạng xã|xã hội|thần chú|có lẽ|bức ảnh|giật mình|chuyển động|đối diện|xung quanh|thời gian|nụ cười|bắt cá|khung hình|người xem|chuyển cảnh|hành động|bình luận|kết quả|một mình|phiên bản|đám bụi|con mèo|cục đá|mặt nước|trước khi|sau khi|một chút|chỉ cần|đơn giản|chắc chắn|chú thỏ|chiếc xe|gia đình|cuối cùng'''.split('|'))
LIGHT=set('một trong của vào cùng các những đang đã sẽ chẳng này mỗi vài mấy bất thấy cả phải vì từ bằng là nếu hay tự còn rất cũng khi đến chỉ nên để như anh vừa sắp con tại tưởng hẳn cho cách đang hãy dần tận cái đầu mới mà cầm tận sao nó'.split())
JOIN=set('nhé nha ơi đấy à không ạ cơ thôi vậy rồi sao quá đâu chứ hả lại được'.split())
def clean(x):return re.sub(r'[^\w]+','',u.normalize('NFC',x)).casefold()
def groups(words,style):
    m=len(words);splits={m:(0,[])}
    limit,chars,tgt,seconds={'yellow':(9,38,6,1.38),'clean':(12,55,8,1.82),'capcut':(10,42,7,1.48)}.get(style,(11,48,7,1.65))
    for i in range(m-1,-1,-1):
        values=[]
        for j in range(i+1,min(m,i+limit)+1):
            text=' '.join(w[0] for w in words[i:j]);dur=words[j-1][2]-words[i][1];n=j-i
            if j>i+1 and (len(text)>chars or dur>2.62):break
            cost=((dur-seconds)/.81)**2+((n-tgt)/4.1)**2+.85
            last=words[j-1][0];end=clean(last)
            if m>2 and n<3:cost+=4.3 if n==1 else 1.8
            if dur<.62:cost+=(.62-dur)*6
            if j<m:
                nxt=clean(words[j][0])
                if re.search(r'[.!?…][”"’]?$',last):cost-=3
                elif re.search(r'[,;:][”"’]?$',last):cost-=1.33
                else:
                    if end in LIGHT:cost+=1.95
                    if nxt in JOIN:cost+=2.25
                    if end+' '+nxt in PAIRS:cost+=7.3
                    if re.match(r'^[A-ZĐÀ-Ỵ]',last) and last.istitle() and words[j][0].istitle():cost+=3
                    if re.match(r'^\d+',end) and re.match(r'^(kg|đồng|triệu|nghìn|phút|giây|lần|tỷ|mét|tuổi)',nxt):cost+=5
                    cost-=min(1.1,max(0.,words[j][1]-words[j-1][2])*3)
            cost+=sum(4.4 for t in words[i:j-1] if re.search(r'[.!?…][”"’]?$',t[0]))
            values.append((cost+splits[j][0],[j]+splits[j][1]))
        splits[i]=min(values,key=lambda q:q[0])
    return splits[0][1]
