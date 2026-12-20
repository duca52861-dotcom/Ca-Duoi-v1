"""Editorial examples written for this app. The input and output stay paired."""
from __future__ import annotations
import json
EXAMPLES={
'ocean':[
('Đoàn thám hiểm ghi nhận bạch tuộc giữa lớp trầm tích. Vẫn còn một phần nhỏ lộ ra. Chưa biết lý do.',[
'Orange octopus near a rock.','Dust above the rocky ground.','Tentacles visible through sediment.','Octopus settling into the sediment.','Orange spot visible in the sand.'],
'Đố bạn theo kịp chấm cam',[
'Để ý chấm màu cam cạnh tảng đá nhé. Bạn đoán nó sẽ biến mất lúc nào?',
'Đám bụi này vừa bốc lên là mình suýt mất dấu nó rồi.',
'Khoan đã, mấy cái tua của con bạch tuộc vẫn thò ra kìa.',
'Đến đây nó mới vùi mình xuống lớp trầm tích dưới đáy.',
'Thế mà nhìn đúng chỗ ban nãy, mình vẫn thấy một mẩu màu cam. Bạn thấy chưa?'])],
'commons':[
('Hạt bắp có nước ở bên trong. Khi đun, hơi nước làm tăng áp suất bên trong vỏ. Khi vỏ bung, phần tinh bột nở ra.',[
'Dried corn in a clear pot.','A corn kernel close up.','Corn in a pan.','Grains changing shape.','White popcorn beside yellow kernels.'],
'Bỏng ngô giấu gì bên trong?',[
'Đố bạn, trong hạt ngô trông khô thế này còn thứ gì khiến nó nổ được?',
'Nhìn lớp vỏ cứng này, mình cứ tưởng bên trong chỉ toàn tinh bột.',
'Thật ra vẫn còn một ít nước. Gặp nóng, nước hóa hơi mà cái vỏ vẫn giữ kín.',
'Hơi nước ép từ bên trong, đến khi vỏ bung ra thì phần tinh bột cũng nở phồng.',
'Thứ trắng xốp mình ăn chính là phần vừa bị nhốt trong cái vỏ vàng bé tí kia.'])],
'film':[
('Hai bạn cùng muốn đi qua đoạn đường ngập nước. Cuối phim cả hai quay lại.',[
'Two people looking at the water.','One person lays down a board.','Both walk over the board.','They turn back to look at it.','A third person walks over the board.'],
'Ai cần tấm ván nhất?',[
'Mình cứ tưởng đoạn phim sẽ hết ngay khi hai người này qua được vũng nước.',
'Một người đặt tấm ván xuống, đầu bên kia vừa chạm tới chỗ khô.',
'Qua được rồi. Nếu cắt ngay ở đây, chuyện chỉ có thế.',
'Nhưng phim lại cho cả hai quay đầu nhìn.',
'Đến khi người thứ ba bước lên, mình mới thấy cái hay của việc để nguyên tấm ván.'])],
'comic':[
('Một chú chim tha len khỏi khăn của bà, quay về tổ.',[
'Bird at scarf.','Bird flies away with thread.','A scarf with a loose end.','Bird nest woven with red thread.'],
'Chiếc khăn đi đâu mất rồi?',[
'Thử lần theo sợi len đỏ ngay chỗ mỏ con chim nhé.',
'Chỉ một ô tranh mà sợi len đã kéo dài ra sau đuôi nó.',
'Nhìn lại cái khăn của bà đi, hụt cả một góc rồi.',
'Tác giả để dành màu đỏ cho ô cuối. Khăn của bà giờ thành một phần cái tổ.'])]}
def pairs(b):
    kind='comic' if b.get('kind')=='comic' else b.get('method')
    out=[]
    for context,observed,title,lines in EXAMPLES.get(kind,[]):
        data={'bối cảnh':context,'các cảnh cần đọc theo thứ tự':{str(i):v for i,v in enumerate(observed,1)},'định dạng':f'Tựa ngắn, sau đó đúng {len(lines)} dòng đánh số có lời đọc.'}
        answer='\n'.join([title,*[str(i)+' | '+v for i,v in enumerate(lines,1)]])
        out.append((json.dumps(data,separators=(',',':'),ensure_ascii=False),answer))
    return out

