"""Vietnamese reading cards, scoped to the exact text of official expedition pages.

Each record contains a topic, an editorial heading, a prompt idea and four
facts. The numbers point to the English sentences from description_facts().
They are never model predictions. Changes in the original invalidate the card.
"""
from core import dataclass,key
ROOT='https://oceanexplorer.noaa.gov/multimedia/'
@dataclass(frozen=True)
class Reading:
    tag:str
    slug:str
    digest:str
    title:str
    subject:str
    codes:str
    question:str
    facts:tuple[str,...]
    @property
    def url(self):return ROOT+self.slug+'/'
    @property
    def links(self):
        return tuple(({0:(3,4),4:(4,5)}.get(i,(int(n),)) if self.tag=='jelly' else (int(n),)) for i,n in enumerate(self.codes))

SHEETS=(
    Reading('squid','okeanos-explorations-express-ex2301-gallery-media-ex2301-dive01-squid','adf4744ec245089e7263',
        'Đôi mắt của mực','mực','21122','hai mắt của con mực này có gì khác nhau',(
        'đoàn thám hiểm bắt gặp mực ở độ sâu 561 mét',
        'lúc đầu con mực trông như đang nhón chân trên đáy biển',
        'nhìn kỹ vào mắt mực mới thấy một bên to, một bên nhỏ',
        'trong họ mực này, đường kính mắt trái ít nhất gấp đôi đường kính mắt phải',
    )),
    Reading('star','brisingid-sea-star-7','06917f889ee8ec09c695',
        'Vị khách cạnh sao biển','sao biển','21222','con giun sát sao biển có thể được lợi gì',(
        'ngay cạnh con sao biển có một con giun có vảy',
        'các nhà nghiên cứu thường bắt gặp loài giun này ở gần sao biển',
        'sao biển bắt thức ăn từ dòng nước xung quanh',
        'theo phỏng đoán, giun có thể lấy mất thức ăn mà sao biển vừa bắt được',
    )),
    Reading('crab','okeanos-explorations-seascape-alaska-ex2304-gallery-media-dive07-crab-eating','21981d3db22a844cd2ed',
        'Ai ăn phần tôm rơi xuống?','cua','21232','ai ăn những mẩu tôm mà con cua đánh rơi',(
        'đoàn thám hiểm bắt gặp một con cua đang ăn tôm dưới biển sâu',
        'trong lúc ăn cua làm rơi những mẩu tôm xuống đáy biển',
        'ở vùng biển sâu thức ăn thường khan hiếm',
        'những con giáp xác nhỏ khác ăn những mẩu tôm rơi xuống',
    )),
    Reading('shrimp','anemones-and-shrimp','2a7e82b98bff5821d6d2',
        'Những hạt dưới bụng tôm','tôm','31233','những hạt dưới bụng tôm là gì',(
        'đoàn thám hiểm gặp một số động vật không xương sống ở vùng biển này',
        'trong đó có hai loại hải quỳ khác nhau',
        'đoàn cũng bắt gặp một con tôm cái mang những hạt nhỏ bên ngoài, dưới bụng',
        'những hạt dưới bụng tôm là trứng đã thụ tinh',
    )),
    Reading('feeder','sea-star-9','b4601858f03660675bb9',
        'Bữa ăn của sao biển','sao biển','11211','khi ăn, con sao biển này duỗi tay ra đâu',(
        'đoàn thám hiểm đang khảo sát vùng biển sâu ở quần đảo Cook',
        'nước biển sâu ở đây rất nghèo chất dinh dưỡng',
        'đoàn thám hiểm đã bắt gặp một con sao biển đang ăn',
        'lúc ăn, những cánh tay của sao biển duỗi ra trong dòng nước',
    )),
    Reading('flapjack','video-playlist-ex2301-dumbo','82b682ceff9b94465669',
        'Chấm trắng trên bạch tuộc','bạch tuộc','31333','những chấm trắng trên bạch tuộc có tác dụng gì',(
        'đoàn thám hiểm bắt gặp hai con bạch tuộc trên đáy biển ở độ sâu 814 mét',
        'khi máy quay đến gần có thể thấy nhiều chấm trắng',
        'những chấm trắng chạy dọc theo các tay, lên đến đầu bạch tuộc',
        'đến lúc ghi nhận, các nhà nghiên cứu vẫn chưa biết rõ công dụng của những chấm trắng này',
    )),
    Reading('sponge','largest-sponge-ever-found','111dbd85c0afc7059b1b',
        'Bọt biển lớn cỡ nào?','bọt biển','21222','con bọt biển này lớn cỡ nào',(
        'năm 2015, đoàn thám hiểm phát hiện con bọt biển này ở vùng biển gần Hawaii',
        'đoàn thám hiểm dùng thiết bị lặn điều khiển từ xa để ghi hình',
        'con bọt biển nằm ở độ sâu 2130 mét',
        'đoàn thám hiểm ước tính nó lớn cỡ một chiếc xe minivan',
    )),
    Reading('red','okeanos-explorations-express-ex2301-gallery-media-ex2301-dive08-redjelly','b20b894360be54ecf12b',
        'Quay sứa đỏ dưới biển sâu','sứa','21222','đoàn quay dùng đèn gì để ghi hình sứa đỏ',(
        'đoàn thám hiểm thấy sứa đỏ trong suốt chuyến lặn',
        'cảnh quay này được ghi ở độ sâu 995 mét',
        'đoàn thám hiểm dùng một thiết bị lặn điều khiển từ xa',
        'đèn sương mù của thiết bị lặn đã giúp đoàn quay được cảnh này',
    )),
    Reading('shark','video-shorts-ex2206-shark','6bd2bad0762af6e5dd66',
        'Đếm vây lưng cá mập','cá mập','35133','Đếm xem con cá mập này có bao nhiêu vây lưng',(
        'đoàn thám hiểm gặp một con cá mập đực ở độ sâu khoảng 600 mét',
        'nó dài hơn 2 mét',
        'đa số cá mập có hai vây lưng',
        'riêng loài cá mập trong đoạn phim chỉ có một vây lưng',
    )),
    Reading('jelly','okeanos-explorations-express-ex2301-gallery-media-ex2301-dive07-bigjelly','84b4747d3b94cfb3bdf1',
        'Đốm trắng dưới tán sứa','sứa','41344','những đốm trắng tròn dưới tán sứa là gì',(
        'đoàn thám hiểm bắt gặp hai con sứa, bề ngang mỗi con gần 30 cm',
        'các tay quanh miệng sứa hướng lên trên nên máy quay thấy mặt dưới tán sứa',
        'nhìn qua mặt dưới của tán sứa có những đốm trắng tròn',
        'nhóm nghiên cứu cho rằng đó có thể là sứa con, họ vẫn chưa xác nhận được',
    )),
    Reading('glass','video-playlist-ex2304-glass-squid','f8a78c2be3010827b4ff',
        'Vệt đỏ trong thân mực','mực thủy tinh','21222','bộ phận màu đỏ ở giữa con mực là gì',(
        'con mực thủy tinh này được quay ở độ sâu 700 mét',
        'ở giữa thân mực có một bộ phận màu đỏ',
        'hai bên bộ phận ấy có phần màu trắng hình lưỡi liềm',
        'bộ phận màu đỏ ở giữa là tuyến tiêu hóa của mực',
    )),
    Reading('bigfin','video-playlist-ex2107-bigfinsquid','87181f5ec80affbe820c',
        'Một lần gặp mực vây to','mực vây to','34533','tại sao đoạn phim con mực vây to này đáng chú ý',(
        'đoàn thám hiểm đã quay được một con mực vây to trưởng thành',
        'độ sâu lúc ghi hình là 2385 mét',
        'loài mực này phân bố ở nhiều vùng biển sâu trên thế giới',
        'tính đến thời điểm bài viết, toàn thế giới chỉ xác nhận khoảng một chục lần quan sát được loài này',
    )),
)
def for_source(url,facts):
    return next((v for v in SHEETS if v.url==url and v.digest==key(facts)),None)
