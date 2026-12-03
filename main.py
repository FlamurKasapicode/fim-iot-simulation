# FIM IoT Simulation - Development
print ("hello FIM")
class Fakullteti:
    def __init__(self,emri,adressa,nr_i_sallave,nr_i_amfiteatrave,nr_i_korridorave):
        self.emri = emri
        self.adressa = adressa
        self.nr_i_sallave = nr_i_sallave
        self.nr_i_amfiteatrave = nr_i_amfiteatrave
        self.nr_i_korridorave = nr_i_korridorave
class devices:
    def __init__(self,emri,salla,device_identifier,current_status):
        self.emri = emri
        self.salla = salla
        self.device_identifier = device_identifier
        self.current_status = current_status
class sesors(devices):
    def __init__(self,emri,salla,device_identifier,current_status):
        self.emri = emri
        self.salla = salla
        self.device_identifier = device_identifier
        self.current_status = current_status
# ky koment esht shenuar nga Flamur Kasapi