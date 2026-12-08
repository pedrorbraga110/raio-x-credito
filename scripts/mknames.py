import json,sys
sys.path.insert(0,'/home/user/work')
import names, sect
out={cd:[names.names[cd],sect.out[cd]] for cd in names.names}
json.dump(out,open('/home/user/site/names.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(out))
