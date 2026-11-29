from pathlib import Path
import csv,json,html,base64,os
import numpy as np,pandas as pd,cv2
from PIL import Image
from IPython.display import display
from matplotlib import pyplot as plt
roots=[Path.cwd(),*Path.cwd().parents]
P=next(q for r in roots for q in (r,r/'Proyecto Integrador P1') if (q/'metadata/registro_capturas.csv').exists())
G=Path(os.environ.get('GROCERY_DATASET',P.parent/'CLASES/datos/GroceryStoreDataset/dataset'))
out=P/'resultados/entrega1'
out.mkdir(exist_ok=True,parents=True)
src=P/'data/propio/imagenes'
split=pd.read_csv(P/'metadata/split_fase0.csv')
classes=pd.read_csv(G/'classes.csv')
labels=dict(zip(classes.iloc[:,1],classes.iloc[:,3]))
public=[]
for part in ['train','val','test']:
 for filename,fine,coarse in csv.reader((G/(part+'.txt')).open()):
  img=cv2.imread(str(G/filename))
  public.append([part,filename,int(fine),int(coarse),labels.get(int(fine))==int(coarse),img is not None])
public=pd.DataFrame(public,columns=['particion','archivo','clase','grupo','etiqueta_coherente','legible'])
public.to_csv(out/'inventario_publico.csv',index=False)
print('Grocery Store Dataset:',len(public),'fotos,',public.clase.nunique(),'clases.',public.groupby('particion').size().to_dict())
print('Etiquetas incoherentes:',sum(~public.etiqueta_coherente),'Archivos ilegibles:',sum(~public.legible))
# %%
import sys
sys.path.insert(0,str(P/'scripts'))
from fase0_preparacion import preprocess_bgr,segment_baseline
fig,axes=plt.subplots(2,3,figsize=(10,6))
for ax,(_,r) in zip(axes[0],public[public.legible].groupby('particion').first().iterrows()):
 ax.imshow(Image.open(G/r.archivo));ax.set_title('Público · clase '+str(r.clase))
for ax,(_,r) in zip(axes[1],split[split.particion=='train'].sample(3,random_state=42).iterrows()):
 ax.imshow(Image.open(P/r.ruta_relativa));ax.set_title(r.clase.replace('_',' '))
for ax in axes.flat:ax.axis('off')
fig.tight_layout();fig.savefig(out/'fuentes.jpg');plt.close(fig)
r=split.query("particion=='train' and tipo=='producto_individual'").iloc[0]
a=cv2.resize(cv2.imread(str(P/r.ruta_relativa)),(224,224))
rot=cv2.getRotationMatrix2D((112,112),8,0.92)
occ=a.copy();occ[84:110,90:120]=0
views=[a,cv2.convertScaleAbs(a,alpha=.75),cv2.warpAffine(a,rot,(224,224),borderMode=cv2.BORDER_REFLECT),occ,cv2.GaussianBlur(a,(5,5),1)]
fig,axes=plt.subplots(1,5,figsize=(12,3))
for ax,img,title in zip(axes,views,['Original','Menos luz','Rotación y escala','Oclusión','Desenfoque']):
 ax.imshow(img[:,:,::-1]);ax.set_title(title);ax.axis('off')
fig.tight_layout();fig.savefig(out/'augmentation.jpg');plt.close(fig)
# %%
manifest=pd.read_csv(P/'metadata/anotaciones_fase0.csv').sort_values(['particion','clase'],ascending=[False,True])
# Contornos trazados visualmente por el asistente, independientes de Otsu.
# Coordenadas de la lámina de originales (5 columnas de 160 x 160).
contornos=[
'64,21 80,21 80,34 88,47 91,59 88,122 83,129 60,129 54,122 53,60 57,48 65,34',
'178,99 190,70 273,69 290,64 299,99',
'350,81 359,70 377,62 390,62 407,70 418,82 421,95 409,113 401,116 385,113 362,101 351,90',
'530,95 551,42 591,40 605,55 630,102 535,102',
'662,39 761,40 754,136 670,136',
'46,231 50,221 57,217 104,217 113,222 115,233 110,238 105,254 56,254 51,238 47,236',
'219,230 224,225 240,223 253,227 256,234 249,256 242,260 229,259 225,255',
'374,207 428,208 421,238 418,278 408,287 370,277',
'506,219 588,219 596,284 508,289 511,270',
'702,193 722,192 724,198 723,217 730,228 733,241 731,280 726,286 708,287 701,281 697,242 698,230 705,218',
'73,341 93,341 93,355 101,370 104,383 99,443 94,452 73,454 66,450 61,433 60,383 64,369 73,356',
'180,384 297,384 298,429 181,430',
'360,397 364,387 376,379 392,375 410,375 427,381 438,390 439,399 431,417 419,429 401,433 381,430 370,423 363,411',
'503,340 613,344 621,460 499,456 505,443 506,359',
'677,362 767,365 762,455 678,460',
'39,540 46,532 62,530 112,530 123,535 127,545 127,581 122,593 115,596 52,596 42,591 38,578',
'206,515 213,510 235,507 248,510 255,516 251,531 248,579 241,585 224,587 213,582 209,569',
'371,550 426,549 428,575 373,577',
'505,594 525,512 588,505 615,575 603,578 529,585',
'702,573 707,565 719,561 730,564 738,572 737,580 729,588 717,589 706,584']
if manifest.archivo.tolist() != ['producto_aceite_oro_01.jpeg', 'producto_arroz_el_dorado_01.jpeg', 'producto_atun_van_camps_03.jpeg', 'producto_azucar_blanca_san_carlos_03.jpeg', 'producto_cereal_milo_05.jpeg', 'producto_margarina_girasol_01.jpeg', 'producto_leche_condensada_05.jpeg', 'producto_leche_deslactosada_artesanal_01.jpeg', 'producto_manteca_vegetal_los_3_chanchitos_05.jpeg', 'producto_vinagre_manzana_natures_heart_05.jpeg', 'producto_aceite_oro_03.jpeg', 'producto_arroz_el_dorado_02.jpeg', 'producto_atun_van_camps_02.jpeg', 'producto_azucar_blanca_san_carlos_04.jpeg', 'producto_cereal_milo_02.jpeg', 'producto_margarina_girasol_05.jpeg', 'producto_leche_condensada_01.jpeg', 'producto_leche_deslactosada_artesanal_04.jpeg', 'producto_manteca_vegetal_los_3_chanchitos_01.jpeg', 'producto_vinagre_manzana_natures_heart_06.jpeg']:
 raise ValueError("El manifiesto cambió. Revisar la correspondencia de los polígonos antes de regenerar.")
scores=[]; overlays=[]
for i,(_,r) in enumerate(manifest.iterrows()):
 img=cv2.imread(str(src/r.archivo));h,w=img.shape[:2]
 points=np.array([tuple(map(int,s.split(','))) for s in contornos[i].split()])
 points=np.rint((points-[160*(i%5),160*(i//5)])*[w/160,h/160]).astype('int32')
 reference=np.zeros((h,w),np.uint8);cv2.fillPoly(reference,[points],255)
 folder=out/'referencias_asistente';folder.mkdir(exist_ok=True)
 cv2.imwrite(str(folder/(Path(r.archivo).stem+'.png')),reference)
 if r.particion!='val':continue
 _,proc=preprocess_bgr(img);mask=segment_baseline(proc)
 ww,hh=round(w*224/max(w,h)),round(h*224/max(w,h))
 x,y=(224-ww)//2,(224-hh)//2
 pred=mask[y:y+hh,x:x+ww]>0
 ref=cv2.resize(reference,(ww,hh),interpolation=cv2.INTER_NEAREST)>0
 dice=2*(pred&ref).sum()/(pred.sum()+ref.sum())
 scores.append([r.archivo,r.clase,dice])
 thumb=cv2.resize(img,(ww,hh)); cs,_=cv2.findContours(pred.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
 cropdir=out/'recortes';cropdir.mkdir(exist_ok=True)
 if cs:
  bx,by,bw,bh=cv2.boundingRect(max(cs,key=cv2.contourArea));cv2.imwrite(str(cropdir/r.archivo),thumb[by:by+bh,bx:bx+bw])
 edges=cv2.Canny(cv2.cvtColor(thumb,cv2.COLOR_BGR2GRAY),50,150)
 thumb[edges>0]=(180,180,180);cv2.drawContours(thumb,cs,-1,(0,0,255),1)
 cs,_=cv2.findContours(ref.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);cv2.drawContours(thumb,cs,-1,(0,255,0),2)
 overlays.append((thumb,r.clase,dice))
df=pd.DataFrame(scores,columns=['archivo','clase','dice']);df.to_csv(out/'dice_validacion.csv',index=False)
print('Dice macro exploratorio:',round(df.dice.mean(),3),'sobre',len(df),'productos de validación. Referencias visuales del asistente pendientes de revisión humana.')
fig,axes=plt.subplots(2,5,figsize=(15,7))
for ax,(img,label,d) in zip(axes.flat,overlays):
 ax.imshow(img[:,:,::-1]);ax.set_title(label+'\nDice '+format(d,'.2f'),fontsize=9);ax.axis('off')
fig.tight_layout();fig.savefig(out/'contornos.jpg');plt.close(fig)
