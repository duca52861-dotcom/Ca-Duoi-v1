"""Extract from nghimestudio/vietnormalizer dd38778731d6ca4e9e670a19abb2df1c901a1852. MIT, see licenses/vietnormalizer.txt."""
import re

class VietnameseTextProcessor:
    """Process Vietnamese text for TTS - ported from utils/vietnamese-processor.js"""
    
    DIGITS = {
        '0': 'không', '1': 'một', '2': 'hai', '3': 'ba', '4': 'bốn',
        '5': 'năm', '6': 'sáu', '7': 'bảy', '8': 'tám', '9': 'chín'
    }
    
    TEENS = {
        '10': 'mười', '11': 'mười một', '12': 'mười hai', '13': 'mười ba',
        '14': 'mười bốn', '15': 'mười lăm', '16': 'mười sáu', '17': 'mười bảy',
        '18': 'mười tám', '19': 'mười chín'
    }
    
    TENS = {
        '2': 'hai mươi', '3': 'ba mươi', '4': 'bốn mươi', '5': 'năm mươi',
        '6': 'sáu mươi', '7': 'bảy mươi', '8': 'tám mươi', '9': 'chín mươi'
    }

    def number_to_words(self, num_str: str) -> str:
        """Convert number string to Vietnamese words."""
        num_str = re.sub(r'^0+', '', num_str) or '0'
        
        if num_str.startswith('-'):
            return 'âm ' + self.number_to_words(num_str[1:])
        
        try:
            num = int(num_str)
        except ValueError:
            return num_str
        
        if num == 0:
            return 'không'
        if num < 10:
            return self.DIGITS[str(num)]
        if num < 20:
            return self.TEENS[str(num)]
        if num < 100:
            tens = num // 10
            units = num % 10
            if units == 0:
                return self.TENS[str(tens)]
            elif units == 1:
                return self.TENS[str(tens)] + ' mốt'
            elif units == 4:
                return self.TENS[str(tens)] + ' tư'
            elif units == 5:
                return self.TENS[str(tens)] + ' lăm'
            else:
                return self.TENS[str(tens)] + ' ' + self.DIGITS[str(units)]
        if num < 1000:
            hundreds = num // 100
            remainder = num % 100
            result = self.DIGITS[str(hundreds)] + ' trăm'
            if remainder == 0:
                return result
            elif remainder < 10:
                return result + ' lẻ ' + self.DIGITS[str(remainder)]
            else:
                return result + ' ' + self.number_to_words(str(remainder))
        if num < 1000000:
            thousands = num // 1000
            remainder = num % 1000
            result = self.number_to_words(str(thousands)) + ' nghìn'
            if remainder == 0:
                return result
            elif remainder < 100:
                if remainder < 10:
                    return result + ' không trăm lẻ ' + self.DIGITS[str(remainder)]
                else:
                    return result + ' không trăm ' + self.number_to_words(str(remainder))
            else:
                return result + ' ' + self.number_to_words(str(remainder))
        if num < 1000000000:
            millions = num // 1000000
            remainder = num % 1000000
            result = self.number_to_words(str(millions)) + ' triệu'
            if remainder == 0:
                return result
            elif remainder < 100:
                if remainder < 10:
                    return result + ' không trăm lẻ ' + self.DIGITS[str(remainder)]
                else:
                    return result + ' không trăm ' + self.number_to_words(str(remainder))
            else:
                return result + ' ' + self.number_to_words(str(remainder))
        if num < 1000000000000:
            billions = num // 1000000000
            remainder = num % 1000000000
            result = self.number_to_words(str(billions)) + ' tỷ'
            if remainder == 0:
                return result
            elif remainder < 100:
                if remainder < 10:
                    return result + ' không trăm lẻ ' + self.DIGITS[str(remainder)]
                else:
                    return result + ' không trăm ' + self.number_to_words(str(remainder))
            else:
                return result + ' ' + self.number_to_words(str(remainder))
        
        return ' '.join(self.DIGITS.get(d, d) for d in num_str)
