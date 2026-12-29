#!/usr/bin/env python3
# KIC2ORC 1.0.2 - footprint librarian, viewer and KiCad converter for OrCAD PCB386+
# Copyright (C) 2026 Michael A. Solis
# Written by Michael A. Solis and Claude (Anthropic).
#
# This program is free software; you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation; either version 2 of the License, or (at your option) any later
# version. It comes WITHOUT ANY WARRANTY. See COPYING.TXT.
#
# SPDX-License-Identifier: GPL-2.0-or-later
"""KIC2ORC 1.0.2 - footprint librarian, viewer and KiCad converter for OrCAD PCB386+ (v203).

Footprints are looked up on KiCad's own site as you ask for them. Nothing else to download.

  python kic2orc.py                         open the window: search, see the part, build a library
  python kic2orc.py  -w -l TOP100.TXT       the same, starting from a list
  python kic2orc.py  -l TOP100.TXT          make every part on a list, one .FP file each
  python kic2orc.py  -l TOP100.TXT -b KICAD  build them all into one library, KICAD.MLB
  python kic2orc.py  -a SMT.MLB -l MORE.TXT    add a list to a library you already have
  python kic2orc.py  -a SMT.MLB  TO-252     add one part to it
  python kic2orc.py  -u SMT.MLB             make its KiCad parts again, from the same KiCad release;
                                            your own and edited ones stay
  python kic2orc.py  -x SMT.MLB             get the parts list back out of it, as SMT.TXT
  python kic2orc.py  -w SMT.MLB             open it in the window
  python kic2orc.py  TO-252                 search, pick from the matches, convert
  python kic2orc.py  part.kicad_mod         convert a file you already have

  options:  -o DIR    put the .FP files in this folder
            -n NAME   module name / file name
            -r 90     turn the part 90, 180 or 270 degrees counterclockwise
            -t "JLC C696092"   your own line of text for the ECO 2 notes
            -v 10.0.9 use this KiCad release (default: the list's VERSION, the one the library was made
                      from, or the latest). To move a library to a newer one:  -u SMT.MLB -v 10.0.9
            -y        take the first exact match without asking; overwrite what is already there

To work without internet, name a downloaded KiCad library zip:
  python kic2orc.py  -w kicad-footprints.zip
  python kic2orc.py  kicad-footprints.zip  TO-252
  python kic2orc.py  -l TOP100.TXT    kicad-footprints.zip

Pad sizes and positions are KiCad's own, to the nearest microinch. Drills go to the nearest 0.0001 inch,
because that is how PCB386+ enters them. Put your exported DRILL.FP in the folder and it is checked too.
What cannot be converted is refused, not guessed. Tested only against PCB386+ v203 files.

Edited by hand: each KiCad part carries its own line of the list on ECO 2, with a key. If you edit one in
PCB386+, change one character of the key. It then shows in red and is never touched, and neither are your
own parts, which have no key. A library that is changed is first renamed to .BAK.

Needs Python 3.6 or newer, and nothing else.

Copyright (C) 2026 Michael A. Solis. Written by Michael A. Solis and Claude. GPL-2.0-or-later, no warranty.

Footprints: KiCad libraries, https://gitlab.com/kicad/libraries/kicad-footprints, CC-BY-SA 4.0.
Credit is written on ECO 2 of each part and in KICADLIC.TXT.
"""
import sys
if sys.version_info < (3, 6): sys.exit('KIC2ORC needs Python 3.6 or newer.')
import os, re, tempfile, struct, math, zlib, base64, zipfile, datetime, json, time
import urllib.request, urllib.parse, urllib.error, http.client
from concurrent.futures import ThreadPoolExecutor

TEMPLATE = (
  'c-oCz2Y6IP*S-l!Aia`CfTapZNu{f#L4uIPY=8tTY_gYR$!0g~Zh&Az5Csc}2!eo$A|TjMK~O+Y#D>5pB8Y(a35pd#MJ&Moo^$U^'
  '?q<XH{5;Re%zI|;%-oqXr`^>uMN!7)mzoQUi>{lRo|<7QcI9U0nM!hVOd08wHjinv)7oHHP4ZuQTAw_%s!w`qdVf>eput%ggERY^'
  'y#9rUBrD46fr@fqfug*CvQ>$qw81<fin1+KQL;mZDM|`(7;rc!0u-qzv!WDbW;EziKjj`p?-Qda+hfrl2Yy>nJSai$<A**y{zo4%'
  'UZURLAN|osNkU)aTr_tpv?c0mifEzTAMX&Lze9lD7q2-ptc7_4^|iNClpVA-dY;yoVpvlU`b6nt2wr<oguX`cPR4hL)Sn44@H?Pi'
  '6!^WH@jEKYY#PG^UMEmzP!~{Fv~>fu*5_$yZEf`TqvyNp>qs=T2ctbze?NMj`dy<aZ;EknCNrDwNl&yZ*uxj}b@l@9S`gN~y${Cd'
  '3tm59jJqQZWjZJWZJB7xLR){}A!y4(nGYI{wh?G6KwBa3NQ^%e?bm^>2i*X|GIwNyazMHIS_gmzqW>V!VDN6l^P@ncK}FydgRsn*'
  'H-Sn)q59s^JDP#ZKx05-LF2$n*3YdRbkI+emoPk|_$f*Sc;i76a27YC?=7HPfoZJU6y=_YAPd?m!K>28u!2<3Bv3WlYEarhld<kv'
  'tkI5o9qJC$ov7D?To`8xup4y`$_A8EQBDI*NBv&V9Ml`}zB5q29sTbBz7zGkKzCz3GlA~`%>tf{@;;RJqnwLp=3yNVpnMSY5b6)3'
  '|9rI3`yTRBwttTDFz5*A3(!%}mmt5ACb@(v*!~F0g(x3Ixd`Jw23m~qmgsuntRM7&ey1NtKe~q`Q%lir8OkTXTaI#)elH{Zp(iHt'
  'o#i=J=x5<KQIl=rt;Cw?jywsX@dG9{>7u7Vt$^q1_-X9RD$p}n%d?=>s6U7GtpTkCtphy|S`XR)f-KK|5%d!1WzZ|2ji6WY+-oRb'
  '2W<jv2E75^7L;2-Z-U+eZ3AyR${nD$K|4YI6Scdy3+sIcYkC*78}uG%4=51rCE9vt9>X3V2b}<Y1v&}(8uVY#H=t9X)1Yrb-+|76'
  'z6bpP`VsUK=x5L`pewi>^v~p{?M1TU{V(boy}d{)*IBf3B82e;Jf8}odlBW9xf;LzF|8c7LMtz>)yfZE*2<Z0X=TmZTIu(JR{r{_'
  'Rv!IUD~JB7m1iz#WqDgaZM?2pIdh;^4lmWpf?BOqrfFr5C$#dF7q#-&y;?c_q~7m$tsIf;&t;q8TDkKkt(<$WR!%&jl_i<2*bu<1'
  'DUd$}XQY&22;4sf=b+%8E4UY=*Oi-Sy{K;j6@l#ZUZitTza9jcR_OKPQU3yEYfuN&Y3myGeYXSugYq?$N2s4))0seClsEMHF%ZsE'
  '!JSwB(EIqK>;>wq<6x|}k6zC~`5CPf1U;+Z4k{Nw&j3T;D0@M)<@+>QQ_hpE!t?DwDWLYC4xo-86Q~oYGpGv)dP=zy<8(v4JLnov'
  '4^U4~FVMB1-k^)<gFCH!L~91ok$(q*{3_q0yj5Ro8<drxSvroyvxA98=SpLME*th`E9!o<4g(K5OMxv>aF>-;I{$q-L(mN1xjL`C'
  '-XD5LafA0a=u47gl+X(bbck{YWhXx}Xo@li<x3zE>;C!}i>VK&ALv$+HIh%%@1S?_H>?x%EcmLQW-rn~(8tO-5cGlqd#!8+Z#!rg'
  '2v<#k-c>@i?h5X|Lf4=hD4ga1g=73HC_VZWcoGC1rQC&*uF}tRXK1heSjQ?ip`<I651K>1AniQ}_Edq6RXQk|zIh7u(V!~*9Ro2B'
  '^qfN1=vvTyewuFr+pWNMD<9I{>F){qtbDB3b+w^vK|A!3(j7F3WE>O(K5Vlxi1dUX`xpE#0rf#359lw@2s$4>O;^!%UIt3UdSK6#'
  'EY#bBdV=5^D6sL0u6h*s9Lg==-v+u{e-G#`Why8X^g1Y5VLhfS2R#Qm4;n-J0)nrg90tKQDhE0%E&iin?XQ#^5jdXCIrS)+K?Qb8'
  'f$yb^p7AMbxxW<c?#+3<!&1>7evY!?$eW|6ev3ZmeGgwbC)%O@mF(^2=LM$wUb^_Tt*pvGu(8UK;Zy0_D(_%18%T~9eetL04;!Uy'
  '>~~E9)i<F1L)w?u29YQz50Fkk`CHiJi-bwlA1D04y*tG7bVvV6=j~9&p#M*#bLZ@$>#IDd-{Zpj-XT?@z|Jd|Nr#^4YbD$oXB0qZ'
  'ZYm=6qRb<i0e$fPxe2U;=^SZIADq8g%tvQDck-{@ss5NQFY{{8T_f6i1D|{0(}@CS0I#<vS_LLOYrVMT5rIjDkIb9WNnkP?(}Vib'
  'HB~}%`98I;H;J}#BkJ`eN9h;u6a7h69<1wgTws!;(Vx5_#G3c8Xx|o6P0BexO&9#NrM`z~r~CN#)+s%yzK~=Sc<qvXJb#U@=c`W+'
  'mGbj8*_Ora8wCEG-uK>g`Mz|Ir#pX~CNSy#p~o(msP5Et{;9=7RuNuJb{zQhlA)x^6cWM&;C0DE=Zoh_hbLJhW(wSgba?l!F>*hF'
  'r=KVH8~2E8A8_lPOUT_)5F04tfnT40k*_|P>Pp~E3;y~?JU^M{yLQl5tPAMw(R>Y|{}Ju8Xujp05(IvX=DQLoRDrSqcvV&(Qs>HS'
  'vVp(__dQc2+CK#@y#Lu^s?#Q(0>1T!eY_ru$<6|2KY3=d=zjtDKSRsn1ilRX>2+h;3LFG;fAIRT@d8Hxe|Ez-xxRSdL&M4w1?~X+'
  'd3HsTz}<ll=Zt4}>L92u@R8gJ@_qUPub5jIAn*;qE9X@OvX4Tt2i&9mLEfLEq>F%;RX_Kx=wAuk{p(hwR+Ip&y#aW7?d&1a?g5(z'
  'zCtEQc^c2J0PfSa3#lIE8oDdMb(3G%C;Gn${G03d2-Y=de-HTL_yRJUeAf>G7vz-RD*B%RF3hbUQBWGu{}S+-PS?zlek0!O`_4W1'
  '{?JQw0k#k6HjdXu{t0m1(C+1g_XDQ|P|$Vd8<suN-@x~TDW?eM5&=({z4k_VpMkqBU(Dy>BHa#L@M0aAPlc4q6yU;_9IU_U&^{aZ'
  '!@DNS`@96$e8FGpx7EPsS0>D(dMmn*z+;Za{8zMZ2kw-*K1|?GfIFvcAoI(*>o{=#J<1P+A0iz9++%BNUQau;`{QJLzS)N7`;F`v'
  '@Z6tHk=j-ANM3-)ocW<ljGqa-|LA0CZAJs13cJ1y`_^>d2p_pX=3XHqVh1j8Ht_zz&sSyuSB$A<`#`bx!@%A9%^{aYLCm160iJ%m'
  ';W;t>ZtDN=r9gqdqW;yP)zZMhNKaQ|$wVusNgo3j)=xbp*9+YJA=f&pzf3VO@RS3;>=y0Q314`060aBSOR0b2(35;uK(7K9JY38A'
  'sukpUC$*0oz$P5AigJu_#LeTSz60KG{;;3Gk#M4yrVd^$?;mi@2}fUf-+<3Gj36_wbR-)G-2IOqzZUIw;OQ&ByNBv@i53vPeDiu~'
  'KY@p?e2ew>V)B!L*B?$gDEAAvSBJqtyg%eO16wn{eMRaIoLsLpd-#4KMpJqK7tXh{KE9jQ2i!e>PMzpq4s83%$?xZn{ivb#iHfuj'
  'vw_XI(;k%a47}N?PLTQ%c-YeJ$E5rc-c!l;o1B7=f#*&cUC8o>_52sOCUYc5U9HLgq4_Q>WqnCXE)hFtKDM4rmGTSupTOPse_bo}'
  '7x0;&cUWH{kD-jB_Fsqb{qBhV6M-L_+Mo5w<7C@_7f;j9mz3}<;BFlcvp=$c^gr<WZT?$CsJ0f^_WkWYvn?iH26+GBm-+eeXx~Be'
  'Z4KQ-81b)i5P04Xz4^Z7(3wzsr9+0dmw}hQz16H}xj!Wo!A?e(LmZ`kjOW_|n;%{Bj22Kqe*y2^-})@UacJ)iJn`T2ydNJ?Tt~RZ'
  'Q!o7s!iO^clJ<}AvXx{i6%w+0Y5dJA9u@5?ffGlrzMkrPD9#3+e&SQ!uOC6LQ*i#)kY`2zJ%s=Lw=31JBbx`@cXZ(`qWv83z8gc?'
  '-mJj-q7giNAL+;PL6@!{aNp{F<kl*E(Ow9=@7>df<$9_A?YX216*Ku>)W7W1zwFCUTtNME*08>F_-Top?<>RDKbQ@C7}z}TtwUnG'
  'KY`~@4hs^#O>1oWzR!P}L3kf<5^&DWr{_xlj_{u<&;LH!vw_XMRxA<i7U21#r;HYO3XS)l4|#uoBYjWLZ#>8TGAYp|gzJl>e%(Oh'
  'eS9a|BT7kpOyi|~{+MY0lE&M+hV|JRjQ2A=|4hzDQXfL|=X^ha_2(TVFTm!{Tw6qQKf>vMOMhc1u)AA7Uf*uoZ{S6VR_;%W7z_Mb'
  '=(5{H|0>{vm-q30O(uU7czx0Yxu4U3dv)o={xI^5%Kd~dZ6(#Cyhl2U`d59&*%tC;S5f=69;_cpNM8XC*g5_uG2Xkt|6bbIhhL5E'
  '549idaFq9lVnb@b>Faw$|9`2y@&^~&LXt0Nwmbg$Li*=jfCDD4>o4#?;C~mL<@2OX9SMAPTUYki$w{67d}iFj4g5ZoivZqqX*<g^'
  '35gSU^W`1ve<0VUGyw1Y;Z;75rzxf&oOkjez7KeQCE=hFslV3&=YF|}^(Fb<uTgvEYSxdh0`CT16}QvQ{y6aGz|XYZ#rk*=#jL>3'
  '#=qkb<NXc1I^kWXt{#*y<k6l>+%4~a2jDeH?@eLb4N3)Go4kkji&9=W!0Xz*?`GK`e;WAtln>aRlhZ#5*tO|HKJR<U#{zb5{^)Zt'
  '{zJf?H$LY3nu+y21>CS@ue1-Z0#Dug38j~mmq;dn_uhCVRJ0!i?)3M46dEg})Q$ts8yi(B+RqaH>+W!Y!=h-9`?7v2!F(x%7Y~v4'
  'b1>lro2nE&))+_l_p#-o-9~s+;%6e3xtH)STU?_33BtY4v%RDsW;5aZ_dX$<Pk9BxtNzLs{r^k&!LMH9{i4{4@QTMce*Tl<%V=7E'
  '&otJpG$!GyKUlvnr(6Z$kfHKCM-oojD&y-q!ry#1n_VA__b}n7p8JjCUCOTz?p^w;=)aM0-dvWS=h6NV;qSYNbe?jWaP;#Z3Ve~U'
  '`Xy&0-o)QHL|XIi)ck#ljVbb)clW~AME~mu?@7$zXDNR}I5zuzsSgR?Gf2jx(+DqlfbH=Wj5nWf-T~I%$0>Kk&$s?j^nZu&qfxA1'
  '*ONa>_>s?8|7|9DC)~P^W=|;QL!xZnw2o3=r4e?{zJcnO@O&xZPENMh^p<wQJv#7xC!wE9_$B)+&IgcBNcim}-tTRcS0nuK)~967'
  'lkn}oNq^@kaMI-qn*}}vyrZZu>q}C~-vb}=e^cK7v%tk44V3!mcVPRZB8SKw{7v|pr|xH82KWl_{5_wa5dB-hNol;C`UKZ0Zv<Rp'
  'spI_21GFE&%a44@`t)APVF3?uNAD+mfc$0P$P?pvzL6B~0PkJ@G-tahh`A29_mEw0i(E|s@P+X`E=Yd@_^<Q+^1e(29y6o!69QKQ'
  'XTQ>UsFYveK`~l<N4c20fREqUO{9&L1;EpGmv0kz1@ImFT)*)7lMDloYZc7$MNY?Cz<=ITtIGHX_~EFORKAPk69NYZ&-p^+RzeX;'
  '_iX>wJekh{Hjj(Fo8vXIkHD8Ertg*c1>mpl`ar(ljlhGBFOvFY0`R~a=aB2J;G2e0Lpby%-d_s3-N2h~u4nyENelW2Ij?@_MftwK'
  'ekqeVKSD`}WxzKsxgg`ejliv@zRv#M{bUb-6AzS>u>J=f0zUOi9Ov)I$o&AkbkuIvXE#&+5I1f5OcT#XLSzEovNJ%=-yithwHqE6'
  'csTIQD^9&Ga#`bm2Xwtd`s=p?pG_Gi{gtPHH<bLu`%OtK^0Z%GbN(eo&*hv1K9*5ELF69K<Ij|lC44_9DH0ALYn3yX?I$G>C=+<O'
  '&z)JEXQ%ur@YuG$Nq@Bn_(a(=Q8M2EtX8$|!grDUci;gJ&$&+KzkuI6I!fB7C#gOB&nW_L1HQ2=K)&A>z!PduvwRJp?=!TXz()4p'
  '<H$cm&=DR#S>Eqnzyo&wp2G4)`2b+^tY4e_LEuY$ewOiTJ>gD=mT^7``!fUh#bs}^KS4>8g}|rhPUZDnOFka3`qJMl59HMD0KPML'
  'qm;kBG~Rcr%-<XbzUBN>j?c-7`xUtF%3$^fNy+&^C~q0Ml=UqIq0zvXcSNxL45a)z@S68_v3=hN+#lGS5z6+HoM6f%jl4EX>c2|h'
  'i=WNl_<sR?69E3bTavtw(}6!|n=k$0dx3i_tXnAMA2@$uhP3CafOkFf0>`7Ys4c*!pL~_=#Y)P}0&kshne%@Xbe{yya!i)_qKh=%'
  '>+i^XVJIT2U5EZ*|CWqs7hrXJ8m}(~<7EPGef~Pumy`=04V<;|`4?Fp>01DB{<d|TFDIvA28}nN{Q%CFqJ0tY>3goc$G!yR=xMx5'
  'wbCDbo5nkLnB{Q*eJ`W&mapXeHyy$S8ZUh$+Z#%{CE_GcA1kBOh|(4EkpaB5M$;E`smB6m-Q1h+CkbU^JMu$bk@3kRz`J^Gv<dtI'
  'jTh`>|M_<Mj!WbHF@*Ckd$67pG~V}XWj^;G8n4|Ae4m0ae=;O{SFhfCq&@^z_bwSI^&jxorL#C+_y)$C37qxNFFQs1bHMo{Hp=*a'
  '6OFe`3s*>qd_?1w9bo&LO1W?vFLi~?C;vj@b#24<i#90$AH?!c%{n96+XC;Z`=)~Pz4R>)`1GY!e10=A-r)9hzCZK(P658DJ)Lg_'
  'zb^%;H8h^%qKt<cX}sE-I9?#9e*um6#{K)H{-E)mjcs}#8t?JDW&U+9@ambbekT1{;4`6%r9bp7;oNIuS=Q-3;)7PrBQx%m_6WGg'
  'p9><Teg?M9Iuj&t0kzNaus+*G`w!gRUe5Ea#``q@pUFDN{#-Qqhrk<OUd#D`0`kWR#}AhJ@Oj`VGg8?9Am-b^)|GyDN`IyUeLwzF'
  '#_!(&ul?bn4jlhuygyLO-nK->7Xh$@MROAi1Wo|Xu@tjDkHh)&Bm6-xk7&;WPTX)UeRfjFNiGGRlrx{>JN$-2DF?0{v552Y<P_Wr'
  'd?42;{m)6jpA>ZE?<u6D>IuJDa+&i3^xYRYy!ICM2a_=W!@xi9eUknEYRW$o_5{iAAuj=sZunZ}i{ByKMavJ<p?pE(uYW-L1LuIt'
  'hxU^3#1-Hp2WGN;%EkDRu<S?9=JV%9a@tJ5TV6cO=W`F*`x2fvf%ls>X$axlH_CXm7`WXxTKsJ#`$l-vV)kES@IH$O2L<Ga{x1VB'
  '3*0|Q;2pqgdY_c}&<}yX{dj*Xf%gG-A3CwOw12?%r58DW6p!)00=_RjeWYmr0eJYXRq}h)S>T|~ugb5;e*;IIna=Tta0*UL>@MdI'
  '1`e7SZx=Y3+Dk)Zd^ZrdVf-lR|BL}1VQv*G^C`gBpWG?+&wSuX?M5t@`6^)b@_Lp}3d&vu?wOR)P3Dtn{CUeb{vxM$KX5?5KREwP'
  'm;5B~roX;nd%2F}8+h~12V}lD2$r>G-wX2lQ!KD;|BJjnQX(ecEzkY9i*pThzQ9}8{Pd2@w*dDTFox~*zi2lD_Z&DjMdr7Fi+5$S'
  'e^Q9{I|;w`qs(VMO89g>`y-E{{dvOq%h{ixL!=+p6(<k7Ec)*!d}2834^o<^2#;96_bG+Ga}(~no8|d-$`?WN7k~OG=l|%XdlB9_'
  'gZ*Lp2$e(lWDov6yoA305FU~*^;;d`LDzH>-;QSzKD&_f(W5B8PI%M1ET5FL-T-`E@8R<PYy!T%&xi_XKY?%PTOjl69|8~SS19%G'
  'LEy!k%X$fX5;$=B#9>k%yYLU4_<mE;Itohv_)&kU?^A(aPV?(2a3S!*=NItzR8lIp06+QN%ipoSpgjW4*u6VbeEVKP*zXE|pZgEq'
  'ZzJ%DDc$(|l7ROBFY7Rvzi0NK@7chYl27pWKR@8Ffmc0tK<fXqz~SrOl;8izDct_y7aV_Ip!@;wlu?6aKCc(>o&P?=-_t0_9Y+1X'
  'TX;MBKDd?Rfg6Xt#Pa(P<?DbutXm@Et69KL{&|D+|CdnvZ@W55eMq>?lbp{zKt4A0PtJQu<|7IB(DW~U>!tijc*lLx|Bb*$lqdf<'
  'EPwgZjd1JjoZtQx+*IHW_2chgT}ARm?J559`$Q4p9lx@C2GjR&;8Cl#^Y@q#`b`b+q_@|;Ec!13&dBV~`hk)(i-9w<21tGQIB-_~'
  'frABJ2HbzZAo+cAIq-migE?NMpmQbgz(GUUe<P#w6!4(IL)l+0ru-%F;33y>ejyC&c^3Gy)d$!=8-n)Dz(a;!&+_;P@D|`F4vnLq'
  '6Dic`E#T#!mvg>47SHbhUU9gB^B)oPI~(AYN3?wC1d9J?Kfaj2`u{!P_ko`}dNaqzVU*tie)`K>*xr*6e*(Pf*sZLOccA?M@H5A6'
  'V}Exj<x_#5Ju&e-pC9=EH2;yCxqlk@t2F-?w{U;@h<A+UKYA<oC#C)s&Hv?XoPU~6-)m_8V-tVpyGr>bn*X?ke~;m$d?n3)qLT9m'
  '6h!<;^M6&v{%|(he*s>7(#rnsIr;z>XZBbeR*TDOGTZF6CUccbRUHwMS?X-?sNoWhcRE!6ZW&DvmDRYM4b?TKu{Mh@v&3SJ_j=Tn'
  '<7^<*m{``JnnpI*O=;<-)Io#OGY6-o;^*aqGLyagn>{XDy=od~vwCU*iY#?%VxhyMx*Qg}slYjnx|O(`^{UI$7=p=6=Ek~8r@akT'
  'sdJkm)x(v*Y)7?SZIi3g!=`dksR$fpX;fXIxz2iwVJdSv?X5At%VR3n%Zk8!ht*Whe=CAYEmm8DI|T2l&lHj8vf1sXJR9b~fB|Ld'
  'bWc=njm2fDqVWq<TXl^mOdozk1J)au>$E#vZ3-Q3yl0gfB35Y1ZmQ<ADXyHXR(VX>qLLGuTccLhn#Nk}4Ql9c+C;4$pKZ5QJL>Q{'
  'rZS7G8Y7rJjdnFM&jy~`=5%N{g4Um75i5#qYA&%`s#JPDh^H>sii!{}cz3iaZ(tNx4ZGD=V>El=KwesF{)?T|%8F2})OK8}^PtgM'
  '-7spr&S^GmT&dGz@zA3AIa8i$_gJDOQyi`jry`^buZxYa)YS)R|9L~};WpK7HKplgx?X1JWu{(c>1BVt9H5s2+vxw5M7gL`gy|K2'
  'Jpp)~F*-23V1i&Zd&3BwUtCY?cZZi)s%kCO=x4XM-I2M@x_aCR95v&R5x8XaEHUBwbNW6Fce<)n(^v?O(`C}-xg};rj2Dw7-IrAn'
  'WVX#9$>5@*P4T2jZpc}=s8j^=%_A|3HaqQByv=BfyH*qT=-dXEi<VsCwCTswoKq1aIOCnpIw&BET@4>$cUD^L`aa;6S*F<>)uz#^'
  'r^aaw9^tZ)wwj?vj&r(dseyOhl-&&H#1^R*m+Ho)ATc#JR60~#Pkpvxm#y07FqJoFRK)N)a5fHX{csCyL^xe}Ic=hTlpd!zRCB$h'
  '3iF0>mpt24o7?G%&T(2BP5IM3G&XMrMp36pIgQCvCs`WoxVTUnny4gtu?zy!-n*fh*d&Wq?X^c+T(z_t`Xy<h$uM%amOC_?!E5Ce'
  'UBxp#%EvHphpTpCQR#TqW=+W^iFP(X#(~4l(^R!y$aOo>ueiZuw>i9e%I#!RVrWS6Y9Nj{!FbWqq#<d`Begk&q?9N4cH_5d@5?t#'
  '+qs3-W*cqt?c%Mv+xd2oDqKoblYx?~ChI6iC~%T|cp0#yCOLEKH&lPhYu76}d2OID>c)3%wqq4iMssbhDsOEVQ>NC{+buZd;Wo68'
  'LW>g@x7brd*Nbm%wCtDbQdz@?^8*6Kd#Nt?Aga3t`Y2MnlunP^#J0Da*V>H^hH+7$WQ}$GlU#;H)WPK_RqZx)lChhx?R<M;i=1^f'
  'a!m{!qV!8sJc*9LP3p#*Q4x(%vHqzlTp63wW%D$~h;f?EF<6t-#(Fi(D6VlWZGH4`I?@u0ha4q-Ch=--DVEO-!DHO0vOUq1f&Th!'
  'a78U{EI1kqtfR^DY%Xjv+G5RWl~Y@Q<RzFbQ&sZIn)OZ6_$@q<nB4$Xs$FzVZ1kB!_~>|Xp<LDOKy<mOc&h5MTk1_EDvsRYiLPkQ'
  'No=x~W}6j4qT1<P+@6lj8giT-4@n)lSJd9VS-V`NDF?fdB;8NmB6ricrsgfp2ky|kgZId7b=&E^+7u(V`H0EJM(@!&`fO<lTn1B`'
  '*x5)Ol7!Jv(K;?wJuFOaPmJL37^7@;Hcy<+D#UwO1oJ90rF+km-fX6HpPABqXG;Hn&6MFiQ%19yGJIyr@SQ2cd!{7AOqwSm<_Oa!'
  'PUCB$gLEUvFoH}Y$YKx#B~@qfM3y++Ha;y4hv(Ql<V<NOlwB>Y9#QPFvNF(MOt!T~b(6M`avCXFnmp)|gctJ|dc_#IT0M>;J}uyD'
  '>KAQbif&x6Q)lSb#MG)$*>1O5S82z^*4(vlbY{cO@*bF<TWm_>zv;2r5N~-MG#$h|@|Fy|kZikGRl7J*21l6NqMHq6O7r2Q`*1RR'
  'IGH}2EFVsPAI<<D&Ojf|pctPOruwqdd|BzftPEdPX1J~hG)6F~eAKOKw63|eAd=WAKJJ#GF*4g#WyI}UxCX|de6)5`Bb;9f&JCPo'
  'jU&Q!V^iB4r?Zw_Pb0TolW(L&I)=6w-HR}=5{0y}i)?5}FxWe<S(`j4;~wOd=6bzIeqFuyY7@vIgY_O|b9>FxIp5JxM@odfLF}x4'
  'r43y=HtW)Sh$wc+jPE(Jp^nyWd`~Y&-MGP8LrWVhLQv!G>a3Q!M;3W6JCSfp9b<*lZG4zKP2)Ce(IFyPBR9UuANATG1G~iu&1y9t'
  'vhls8Tj(PuDF!#zr!n5pXk3DU-O>`8hhSxvO7ERbq7DTXca2X=JARZ?CO&PEWVMW|Yx4cPB!vAy<7~`mX`#WTs97io3@Dyzu?OZL'
  'OsEaWL1raz1Znqx+(wI|RjF!iJsLR%hsP3_<8n@O1n1E`9O1GwhK%Bf#89P&Lj@N@=xiD&SgT^VaIK~f8dL#S#yKr;T#e16M&-Jk'
  'Zg-8vMm`HCl$scM&IW8r*i8)<tILADPcvmSfpjQmV~eR2k4GDunPUiw3dz56LoOQOa~3)%b>Om9r8ITOcHwQ^C{zj^-Eg7e3^AXr'
  'N>fPg2ygozAtb&G$6xCX6Odf_NOO&InjTQmMV5_p>>*|kjY-uo+y<PKgA)o7{17QXo-SA$qcqo@0B_txMz7T3aTiIMbjNTHW2obf'
  'VwSGvN}LU_*u*HnIoP$sqU=M50&){e)k!KMvMS09xM2z`94lc}@!YIy1uX$b?6yX>l>f-#HYh<kf!lD7i1?8F=we(_Hu~}sOppQ$'
  'LpB4a^*{UQK1AmnyOWN>IaTE@$oZ+{)il66*HnSKeKrZ0Dc=fpOM2N$*SVv|I2zolmEt9}fURV5p3_w1<jW1!PUk?O!#D(9YLYH8'
  'y0kQjlUt97@*Q+<tx^X!nsTr%X$P&bS_6cy0Fm4bCoX_JLh=x(JJiGympYYI*rZ8XN=e_2SnWON$m#CWUc1|uQncitD-9itm_nW8'
  'bjb}&8E%_y8iOEP>mrf`nw-SzTUBVctJM%-&62p|%{2(ausd$ZBiQ;Ib#9u77QmB@tAPtx=zyDQu~XJd>uSo(!YNea`io_>Z`m&w'
  'H>N;saM@@!W(SY9%uu-&Z^i<vD4FSWlXwre*z651HBQ@x666_d6mrwB?u1g+#pCBsr=f7uHGVixotu}>BS!Hlo3vCpF=A*Vp^_T3'
  '&EY=7;Q*U>5oY8Vs%nrbcUMAYMTan6yuK|744}-h^SYBvn`-Us^U6)(mx!7*{+Rj@y#sWsULB=Qf{V}9Qo24my9gI6T7LfMgSgjW'
  'bxw;na3DH%8>I$Zjgba6y-k7v(?F&%4&E^%zl6e6h<%lct>G;wcEDX1GbI>VhN+^Ae5xlJ8OF)H8jQ2W(#2A>O%~H7dhrbNMSC^S'
  'kV#$~<BZ-d#wk-UB2=AAwHnSw%-yNwM#CbKTkb)t>D+RYaamXCVq9Omw`_`)wQJ5ctSPQ}8?7d#In%ffpGM;fI_MgLJl?T3r=8tW'
  'w_Hh=t2G-|lybE`w6d;OYc#I#s-280jU27kIbBVX8Yi(~E#Z<$led+~I9n6fI6MS=x{dOCV*IvE48sHwO<bBGz6lzqFtEMnusNE|'
  'AsJqCNUk=Agx+&BJ!_aFNc)1}{b7NvPs?8j7+gJ1&&_R{=hvAV?VUiU5W|bZoszDa9Bv_f?ma9!zm!l9mbJFVHu=RV*~s<IWrvNm'
  'xowqtLOEOj_G}^q(tHIG9>GLsJF046VXX<xvVg@^RSoqv)f#6^xd~>|=W*Kcz|_8}8L9j?t96Of-dOE)1anH3_9LvwX_6okKzu7F'
  '96@G9vnm9m(d^BMWxFF2{>+Qldo^Px=pPhHVO!zL@ck!#_*euAZ2D;#kxhOIW6hC+#q(6vFe98T6d8R&VPv`lh&A@rd7a2_!<RIC'
  'r^9Pw&_SufTgY{~9MIH0J(~Opy+^y|Jt!@qxACVyoKmCqc`KyIiEgHGc*g+x6Jo|zX*iIpIwK!OKY;$|4^TCbtNKp?RBM#(7HXRf'
  '2dKTy(EJe!fy<oa?!jwC9y`UWwbWLR;F26vPBymlY82lH5i*j~rnluaIxKZ`4ltI|`HIl=wRU2Vwo&B#HuHI+y#~hv?vQK`9;l?o'
  'C_|Qy-RU^-EkSelO{EZYcN9!C-DOg`qu`C=T%FTMA<*fT8$m_*7+$<41?66-BA!1O$j=wzgKEp{3M5~xx0N|>qe6VX;3%pYGhQ;a'
  'iq0lqj+j(5W3@P<p&z+WHrH*r7Po3-C&|9#4O@^;@*TxII!`bY^z}FIEZ)o5RbQA-SDkO{O7)hy>U=|21oYTg$X=SPrOR4|tYwC2'
  'M|~R~brOY<tcVdZ%1B`<zB08H!A`c@)D&BH)O8_$x8~4?L*zooR83_ja?m!$p$n`kay@Q6e9<4*ta^J+Ra&Z84%jW%f^;`K*U957'
  '_&$Y*O@BXw{ZAG_l5bNSz07dC(`hAr<JM*mFLF9cC<kQaz`MxVl${P2fbT?<Syipr33`?WqF+_$FH+_tMiO^GXvj9ws=pk$v~8)m'
  '&`s-5-FR6o1CT^3wK*Hy_Qqx->HS5_U~lA1Vl*Cexa}NvYlFucZ>G*mxJu$G+9zj~eD!oyyZ@1?isv@UQnkSL$xwwfC8wf&@=~FO'
  'lvG?x*{Igzp#yLL*J%H%Q4i8}P8WFubrwehG?NzDRk4=zz&r3u^Go;3@XPee^6T$6z;9rTG_SeHZFm|{^Bd%!mg=9D=AV}CpO)dD'
  'mg%3C<)7ByKW%`2+CcxbLH_Bf{^@D{>FNII8UE>+{^?o%>HYoF2l%HC{6FEKo9O'
)

LIBFRAME = (
  'c-qBSX>3(h5I*O=*Y<Uz6*a-CP!(Ae6%`c`;fV@}hy@qwf)o`+iG~;z6aPE{G5m9hiGYY~3K|i_4FzSXN?A%v+4r(<E(KZ2($;V8'
  'e7C*5IsP;8C6ljnX3m_MxpU^6(;S1JH740B&nJ^+Ord#KM$Ms#hEii1jQ$$+@Jo$r?c;=Q#$=i1Kbe%A-1PU<w``;ASVMz(r!r=|'
  '5FY~;4rt=z5nD1pSQjpubkKtFij7VZ6C}~k0A@yXT)*8tjp<<gI2J7jmKn1!9ZswO8hE-A=y}$x@_Fm)C#>qXg#Kz{#>jX%umQNn'
  '=RH&5^PZ{n`M6o@^Knz<^9i%g=M!eV&*z&BJ{r3b2=jIm5P7njbv(I6$CF!iJh{!EZ<5<pZg!~L>{Pkg1(e)Y10|=sfs(&HK*`-+'
  'pyX&DP;#~(DET@7ly7<vm@Tyc%mE$-<^qoZTL6#h`hGs9GJjG%fq#L&f&c%vpSIALi}ZW>l)<`KZ<}Q0B<ql^A>}$`6(rZZN>U4l'
  'Y%R$(uZraIa~;VwZ#^mDkZmAkIb<72nGV?|k}HPIBv)Rxkg^@Jtt6M9+emp1*>;jEh8?6}--l&8Nofw*E>g@Pt0tv8WV=Z@4%r@3'
  '3x{kk$vR~FNUj+6lU%+WAh}{VNOHw~h~$dlFv%6e5t1v0qojD~8%duS#lHDF#{Q7~4*fs5um56SsFA*a@ng~#fXAh8q>TBS`}+h?'
  '>f$7D$=k-9;yypkzELasn0JPK;w&&9cn(;PiRYys0PBF&@TndszBRDlz+t}+S*v{qt$&Qf6$476iwnYF8qfouE^_c0f+_!O@cUAx'
  ')xMM^<Iu|n#-NvDwGZY3E8&0KgWr&+dD;ilfu7g{E`y&5U@0&YxD=S>Y2VBS#xXBP<^gj(?Ry^Z0;vPBTc~+&#r`}P*oy04!Z<}f'
  'o^m<W3n;(T>i4+J>Ux)3^{+MOwXvG-LaTYZg891A>i4|LYW~|YA6GLU?W}&s_E!DvVD<ZTwEA7epRV+$9q=0Zb1nVpM1QWMKiAWr'
  '8|aVBFXa68z|Nd^Bj?=|io2S6H$$Nd^=_fwt<<}X@pQFXN4EpTem7tecn1)l-E<c}Vc<?d80aAg13d*{Aj!J9%W8f05`=-ft=9KF'
  'R__t_TD?E?wt8>qWA(n!*XljtKIWsJk4baCk1125<Mx=McU&<ZzTZp%_Gg?AFwOyt^FhWb`bp|91r||%AmxLYhliMlhZ*-HjPp^('
  'C3f;@XC`nk*OT!P952Sa$7ug?%AcS=Pja0h%=1&s^H8o=!aNUSo}cFW&oIx=GS9MJXRbFK^Pb~+&vU&IT<-<O_afJoS`?fRx;%=W'
  '^eoXE3TheROCtP4+ngT>x-i5~ipXD%$Ult8Uy;2N;$MyEPmbun9+7_p`3E6>N<@EjME_&koSz!ee^d5wh@S@eblb$wz~6&I@|oZZ'
  'Li~G?_2dpYJT!k=gr6SaXGHk<pyCk!eS}{`KHOjW0Y70qe9C&5#d?^{diad>@Hy*UYAPpq=d@vAa7^asw{JccbBtw%-aNrrMo3Tk'
  'dViUluf7N8w)D?Vx=yleF5W70o7ZON*Yxkk_2m7Q$2U;KX1c>>Q7QI&X>*(M*7`S_ey`=3UJ!X#1^Pjpvxg~`ykyK5)}+MOIl#dF'
  'sQ3BK<lC`!mSPZNYN6tY#f+y+v8GCK>jA~?HHwGo6pJs`4P4t+G1XPE_aMc-Be}sxD|VQqIB$+(&1%Irs;PHEu}^`%ViUa;mkd-K'
  'KTfe^r(#i;n4hO2)|~9YFRi{w=CYU1V-0@AGi^R=@N1rF-|&q6mS^mDp<W%-@+7Hw+FL+-Kd`2Mq}_$IyC`&424}+%;7^?YGv_bn'
  '{3V<pj-w-R1@+6QznuENQU6!2_Y2o6WgN>G$I?(7eQ6h0BD0eAR?*&S+9{|08t%yoo(+{eL)V7R9^L_ZY=EJY){GTDPXWd5X`tAZ'
  '`%w|^r}Dpy|BB>ZS<LmTV7r#<p5eM@ffCO-pu}??DDl(*#qWBc#MJ<lGY^|{tTY@e=r#3>Jg;fL{R3ffD`x'
)

SILK, PASTE, MASK, COMMENT, ECO2 = 0x40000, 0x20000, 0x80000, 0x1000000, 0x1000002
ALLCU, FCU, BCU = 0x40000002, 0, 0xFF
NOMASK, NOPASTE = 4, 8
GUARD = 2800                       # solder mask guard, microinch
RECT, OVAL = 0, 4
BSILK, BPASTE, ASSY, ANY = 0x400FF, 0x200FF, 0x100000, 0x400000FF     # solder side silk and paste, Assembly Drawing, all layers
ZOOM = 2880                        # every part and library opens at this zoom: microinches per screen dot, bigger = further out
SHOW_DRILLS = 4                    # the 'Show Drill Hole' setting

CREDIT = '''KiCad footprint credit and license

The footprints (.FP and .MLB files) here made by KIC2ORC come from the KiCad
libraries, by the KiCad Library Team and community contributors.
  Source:   https://gitlab.com/kicad/libraries/kicad-footprints
  License:  Creative Commons CC-BY-SA 4.0
            https://creativecommons.org/licenses/by-sa/4.0/legalcode
  KiCad's terms, with their exception for use in designs:
            https://www.kicad.org/libraries/license/

Changes made: converted to OrCAD PCB386+ format by KIC2ORC. Rounded pads are
squared, drills are rounded to 0.0001 inch, and some parts are turned, renamed,
or have notes added. The original KiCad name is on layer ECO 2 of each part.

Boards designed with these footprints need no credit and stay under your own
terms. If you pass on the footprints themselves as a collection, keep this file
with them and share them under the same license.

Provided as is, without warranty. KiCad does not endorse this conversion.
'''

class Refuse(Exception): pass
def pk(*a): return b''.join(struct.pack('<I', int(x) & 0xFFFFFFFF) for x in a)
def ch(t, body=b''): return pk(t, len(body)) + body
def U(mm): return int(round(float(mm) / 25.4e-6))
def mm(u): return u * 25.4e-6
TABLE = []                         # sizes from your own exported DRILL.FP, if it is in the folder
def DR(m):
    """drill size the way PCB386+ enters it: nearest 0.0001 inch, or your table's own value if that is the same size"""
    if not m: return 0
    d = int(round(float(m)/25.4*1e4))*100
    near = [t for t in TABLE if abs(t-d) <= 10]
    return min(near, key=lambda t: abs(t-d)) if near else d
def read_table(path):
    with open(path, 'rb') as f: d = f.read()
    if b'Drill List' not in d[:84] or len(d) < 92: return []
    n = struct.unpack_from('<I', d, 88)[0]
    return [v for v in struct.unpack_from('<%dI' % n, d, 92) if v] if len(d) >= 92+4*n else []

# ------------------------------------------------------------------ KiCad reader
def parse(text):
    st = [[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', text):
        if m.group(2) == '(': st.append([])
        elif m.group(2) == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(m.group(1) if m.group(1) is not None else m.group(3))
    if len(st) != 1 or not st[0]: raise Refuse('not a complete KiCad footprint file')
    return st[0][0]
def get(e, k):
    for x in e:
        if isinstance(x, list) and x and x[0] == k: return x[1:]
def xy(v): return float(v[0]), float(v[1])
def rot(x, y, a):                  # KiCad: positive angle = counterclockwise on screen, Y down
    r = math.radians(a); return x*math.cos(r) + y*math.sin(r), -x*math.sin(r) + y*math.cos(r)

def slabs(pts):
    """split an axis-aligned polygon into rectangles; None if it has slanted edges"""
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i+1) % n]
        if abs(a[0]-b[0]) > 1e-6 and abs(a[1]-b[1]) > 1e-6: return None
    ys = sorted({round(p[1], 6) for p in pts}); out = []
    for y0, y1 in zip(ys, ys[1:]):
        ym = (y0+y1)/2; xs = []
        for i in range(n):
            a, b = pts[i], pts[(i+1) % n]
            if abs(a[0]-b[0]) <= 1e-6 and min(a[1], b[1]) < ym < max(a[1], b[1]): xs.append(a[0])
        xs.sort()
        for x0, x1 in zip(xs[::2], xs[1::2]): out.append((x0, y0, x1, y1))
    return out

class Pad: pass
def read_pads(K):
    pads, holes, loose, slots, left, squared = [], [], [], [], set(), 0
    for e in K:
        if not (isinstance(e, list) and e and e[0] == 'pad'): continue
        p = Pad(); p.name, p.kind, p.shape = e[1], e[2], e[3]
        at = get(e, 'at'); p.x, p.y = xy(at); ang = float(at[2]) % 360 if len(at) > 2 else 0.0
        w, h = xy(get(e, 'size')); L = get(e, 'layers') or []
        if get(e, 'padstack'): raise Refuse('pad that is different on each layer')
        if get(e, 'backdrill') or get(e, 'tertiary_drill'): raise Refuse('back-drilled hole')
        if p.kind != 'np_thru_hole' and not (w > 0 and h > 0): raise Refuse('pad with no size')
        p.cu = [l for l in L if l.endswith('.Cu')]; p.L = L
        d = get(e, 'drill'); p.drill = 0.0; p.slot = None; off = (0.0, 0.0)
        if d:
            nums = [float(x) for x in d if not isinstance(x, list) and x != 'oval']; of = get(d, 'offset')
            if len(nums) > 1 and abs(nums[0]-nums[1]) > 1e-6: p.slot = (nums[0], nums[1])
            elif nums: p.drill = nums[0]
            if of and (float(of[0]) or float(of[1])):
                if not p.slot and nums: raise Refuse('pad offset from its hole')
                off = xy(of)
        if p.kind == 'np_thru_hole':
            if p.cu and (w > (p.slot or (p.drill,))[0]+.02 or h > (p.slot or (p.drill,))[-1]+.02): left.add('copper around a bare hole')
            if p.slot: slots.append((p.x, p.y, *p.slot, ang, False))
            else: holes.append((p.x, p.y, p.drill))
            continue
        if p.slot: slots.append((p.x, p.y, *p.slot, ang, True))
        if p.kind == 'thru_hole' and not p.drill and not p.slot: raise Refuse('plated hole with no drill size')
        front, back = [any(l in (q, '*.Cu', 'F&B.Cu') for l in p.cu) for q in ('F.Cu', 'B.Cu')]
        if (p.drill or p.slot) and not (front and back): raise Refuse('plated hole without copper on both sides')
        if front and back and (('F.Mask' in L) != ('B.Mask' in L)) and '*.Mask' not in L and 'F&B.Mask' not in L: left.add('mask on one side only, opened on both')
        def own(*k):                                        # a pad's own setting wins over the part's
            for z in (e, K):
                for q in k:
                    if get(z, q): return float(get(z, q)[0])
        g = own('solder_mask_margin'); p.guard = GUARD if g is None else U(g)
        p.pm, p.pr = own('solder_paste_margin') or 0.0, own('solder_paste_margin_ratio', 'solder_paste_ratio') or 0.0
        rr = get(e, 'roundrect_rratio')
        if p.shape == 'custom':
            boxes = [(-w/2, -h/2, w/2, h/2)]
            if (get(get(e, 'options') or [], 'anchor') or ['rect'])[0] == 'circle': raise Refuse('custom-shaped copper')
            for g in get(e, 'primitives') or []:
                if g[0] != 'gr_poly' or any(q[0] != 'xy' for q in get(g, 'pts')) or float((get(g, 'width') or ['0'])[0]) > 0: raise Refuse('custom-shaped copper')
                s = slabs([xy(q[1:]) for q in get(g, 'pts')])
                if s is None: raise Refuse('custom-shaped copper')
                boxes += s
            kind = RECT
        elif p.shape in ('rect', 'roundrect', 'circle', 'oval'):
            boxes = [(-w/2, -h/2, w/2, h/2)]
            pill = p.shape in ('circle', 'oval') or (p.shape == 'roundrect' and rr and float(rr[0]) >= 0.499)
            kind = OVAL if pill else RECT
            if get(e, 'chamfer'):
                if float((get(e, 'chamfer_ratio') or ['0'])[0]) > .26: raise Refuse('chamfered pad')
                left.add('cut pad corners')
            if p.shape == 'roundrect' and not pill: squared = 1
        else: raise Refuse(p.shape + ' pad')
        if off != (0.0, 0.0): boxes = [(b[0]+off[0], b[1]+off[1], b[2]+off[0], b[3]+off[1]) for b in boxes]
        round_ = kind == OVAL and abs(w-h) < 1e-6 and off == (0.0, 0.0)
        if not round_:
            if abs(ang/90 - round(ang/90)) > 1e-6: raise Refuse('pad at %g degrees' % ang)
            if ang:
                nb = []
                for b in boxes:
                    a, c = rot(b[0], b[1], ang), rot(b[2], b[3], ang)
                    nb.append((min(a[0], c[0]), min(a[1], c[1]), max(a[0], c[0]), max(a[1], c[1])))
                boxes = nb
        p.boxes, p.style = boxes, kind; p.extra = []
        if (p.pm or p.pr) and any(l.endswith('.Paste') for l in p.L) and not p.drill and not p.slot:
            win = []                                        # KiCad's paste size for this pad, drawn as its own opening
            for b in boxes:
                dx, dy = p.pm+p.pr*(b[2]-b[0]), p.pm+p.pr*(b[3]-b[1])
                if b[2]-b[0]+2*dx > .01 and b[3]-b[1]+2*dy > .01: win.append((b[0]-dx, b[1]-dy, b[2]+dx, b[3]+dy))
            if not p.cu: p.boxes = win
            else:
                p.L = [l for l in p.L if not l.endswith('.Paste')]
                for l in p.cu:
                    if l in ('F.Cu', '*.Cu', 'F&B.Cu') and 'F.Paste' in L or l in ('B.Cu', '*.Cu', 'F&B.Cu') and 'B.Paste' in L:
                        p.extra += [(PASTE if l != 'B.Cu' else BPASTE, *b, kind, 0) for b in win]
        (pads if p.cu else loose).append(p)
    # paste-only and mask-only openings ride on the copper pad they sit on
    for q in loose:
        lay = [l for l in q.L if l.endswith('.Paste') or l.endswith('.Mask')]
        if any(l.startswith('B.') for l in lay): raise Refuse('bottom-side paste or mask opening')
        best = None
        for p in pads:
            if p.drill or p.slot or not any(l in ('F.Cu', '*.Cu') for l in p.cu): continue
            for b in p.boxes:
                dx = max(b[0]+p.x-q.x, 0, q.x-(b[2]+p.x)); dy = max(b[1]+p.y-q.y, 0, q.y-(b[3]+p.y)); k = (math.hypot(dx, dy), (b[2]-b[0])*(b[3]-b[1]))
                if best is None or k < best[0]: best = (k, p)
        if best is None: raise Refuse('paste or mask opening with no copper pad')
        for l in lay:
            for b in q.boxes: best[1].extra.append((PASTE if l.endswith('.Paste') else MASK, b[0]+q.x-best[1].x, b[1]+q.y-best[1].y, b[2]+q.x-best[1].x, b[3]+q.y-best[1].y, q.style, q.guard))
    return pads, holes, slots, left, squared

def elements(p):
    """pad stack elements: (layer, sizeX, sizeY, offX, offY, style, drill, attributes, mask clearance)"""
    top, bot = any(l in ('F.Cu', '*.Cu', 'F&B.Cu') for l in p.cu), any(l in ('B.Cu', '*.Cu', 'F&B.Cu') for l in p.cu)
    m = any(l.endswith('.Mask') for l in p.L); pa = any(l.endswith('.Paste') for l in p.L)
    lay = [ALLCU] if p.drill or p.slot else [FCU]*top + [BCU]*bot
    if not lay: raise Refuse('pad on an inner layer only')
    attr = (0 if m else NOMASK) | (0 if (pa or p.drill) else NOPASTE)
    out = []
    for l in lay:
        for b in p.boxes: out.append((l, U(b[2]-b[0]), U(b[3]-b[1]), U((b[0]+b[2])/2), U((b[1]+b[3])/2), p.style, DR(p.drill), attr, p.guard))
    for l, x0, y0, x1, y1, s, g in p.extra: out.append((l, U(x1-x0), U(y1-y0), U((x0+x1)/2), U((y0+y1)/2), s, 0, 0, g))
    return tuple(out)

# ------------------------------------------------------------------ OrCAD writer
class Names:
    """PCB386+ name table: 256 chains; hash h=h*p+c seeded with the length, p=2,3,5,7 for the 4 stored bytes, 11 for the chain.
    Every chain is sorted by hash, highest first."""
    def __init__(s, buckets, ents, text):
        s.b = list(struct.unpack('<256I', buckets)); n = len(ents)//16
        s.e = [list(struct.unpack_from('<4I', ents, 16*i)) for i in range(n)]; s.t = text; s.ix = {}
        for i in range(1, n):
            o = s.e[i][1]; s.ix[s.t[o+1:o+1+s.t[o]].decode('latin1')] = i
    def add(s, name):
        if name in s.ix: return s.ix[name]
        raw = name.encode('latin1', 'replace')[:255]; h = 0
        for k, p in enumerate((2, 3, 5, 7)):
            v = len(raw)
            for c in raw: v = (v*p + c) & 255
            h |= v << 8*k
        y = len(raw)                                        # which chain: same running formula, p = 11
        for c in raw: y = (y*11 + c) & 255
        n = len(s.e); q, j = 0, s.b[y]                      # a chain is kept in order of the stored hash, highest first;
        while j and s.e[j][2] > h: q, j = j, s.e[j][0]      # PCB386+ stops looking once it has passed the place
        s.e.append([j, len(s.t), h, 0])
        if q: s.e[q][0] = n
        else: s.b[y] = n
        s.t += bytes([len(raw)]) + raw; s.ix[name] = len(s.e)-1
        return s.ix[name]
    def dump(s):
        return ch(0x8FC0, ch(0xFC3, pk(*s.b)) + ch(0xFC1, pk(len(s.e)) + b''.join(pk(*x) for x in s.e)) + ch(0xFC2, s.t) + ch(0xFFF))

def template():
    d = zlib.decompress(base64.b85decode(TEMPLATE)); r = []; i = 0
    while i < len(d): n = struct.unpack_from('<I', d, i)[0]; r.append(d[i+4:i+4+n]); i += 4+n
    return r

def turned(K, deg):
    """rotate a whole footprint about KiCad's origin; deg = counterclockwise on screen, multiple of 90"""
    def pt(v): 
        x, y = rot(float(v[1]), float(v[2]), deg); v[1], v[2] = repr(round(x, 7)+0.0), repr(round(y, 7)+0.0)
    for e in K:
        if not isinstance(e, list) or not e: continue
        if e[0] == 'pad':
            a = next(x for x in e if isinstance(x, list) and x[0] == 'at'); pt(a)
            a[3:] = [repr(((float(a[3]) if len(a) > 3 else 0.0) + deg) % 360)]
        elif e[0] == 'fp_text':
            a = next((x for x in e if isinstance(x, list) and x and x[0] == 'at'), None)
            if a: pt(a); a[3:] = [repr(((float(a[3]) if len(a) > 3 and a[3] != 'unlocked' else 0.0) + deg) % 360)]
        elif e[0] == 'zone':
            for g in e:
                if isinstance(g, list) and g and g[0] == 'polygon':
                    for q in get(g, 'pts') or []:
                        if q[0] == 'xy': pt(q)
        elif str(e[0]).startswith('fp_'):
            for x in e:
                if isinstance(x, list) and x and x[0] in ('start', 'mid', 'end', 'center'): pt(x)
                elif isinstance(x, list) and x and x[0] == 'pts':
                    for q in x[1:]:
                        if isinstance(q, list) and q[0] == 'xy': pt(q)
    return K

ORIGIN = 1                         # inches: where the part's center sits in the .FP file
ORIGIN_X = 2                       # inches; Y starts at ORIGIN

# The first lines on ECO 2 are the part's own line of the parts list, and a key made from them. Change any
# character of them in PCB386+ and the key no longer fits: the part is then a special, and is left alone.
OWN, EDITED = 'your own part', 'edited by hand'
KEYLINE = 'KEY: %s  CHANGE IF EDITED BY HAND'
def key(kid, turn, version, note): return '%04X' % (zlib.crc32('|'.join((kid, str(turn % 360), version, note)).encode('latin1', 'replace')) & 0xFFFF)
def clean(note): return ' '.join(re.sub(r'[^ -~]|[|#]', '', note or '').split())
def origin_lines(kid, turn, version, note):
    return ['FROM: ' + kid, 'TURN: %d' % (turn % 360)] + (['KICAD: ' + version] if version else []) + (['NOTE: ' + note] if note else []) + [KEYLINE % key(kid, turn, version, note)]
def origin_read(lines, loose=False):
    """-> (kid, turn, version, note), or the reason this part is a special. loose = never mind the key: what it was made from, or None"""
    q = []
    for x in lines:
        if x.startswith('  ') and q: q[-1] += x[2:]                         # a long line goes on in the next
        else: q.append(x)
    f = {}
    for x in q:
        a, _, b = x.partition(': ')
        if a in ('FROM', 'TURN', 'KICAD', 'NOTE', 'KEY'):
            if a in f: return None if loose else EDITED
            f[a] = b
    if 'KEY' not in f and not loose: return EDITED if 'FROM' in f else OWN
    kid, turn, version, note = f.get('FROM', ''), f.get('TURN', ''), f.get('KICAD', ''), f.get('NOTE', '')
    if loose: return (kid, int(turn), version, note) if turn in ('0', '90', '180', '270') and re.match(r'[^:]+:[^:]', kid) else None
    if turn not in ('0', '90', '180', '270') or ':' not in kid or 'KEY: '+f['KEY'] != KEYLINE % key(kid, int(turn), version, note): return EDITED
    return kid, int(turn), version, note

def bad_name(n):
    """why a new part cannot have this name, or None"""
    if not n.strip(): return 'it needs a name'
    if len(n) > 40: return 'the name is too long, 40 characters is the most'
    if re.search(r'[^ -~]|[|#]', n): return 'the name can only have plain letters, digits and signs'
def convert(text, name, today=None, turn=0, extra='', version='', shop=None, kid=''):
    """one .FP file; or with a shop, one more part for a library"""
    if bad_name(name): raise Refuse(bad_name(name))
    o = ORIGIN
    try:
        while True:                # a big part moves out by whole inches so nothing goes below zero
            r = build(text, name, today, turn, extra, o, version, None, kid)
            if r[3] >= 0: return build(text, name, today, turn, extra, o, version, shop, kid)[:3] if shop else r[:3]
            o += 1
            if o > 60: raise Refuse('too big')
    except (IndexError, TypeError, ValueError, KeyError, AttributeError, OverflowError, StopIteration, RecursionError, struct.error): raise Refuse('cannot be read, something in it is not as expected')

class Shop:
    """names and pad stacks shared by every part in one file"""
    def __init__(s):
        s.head, s.schema, s.drill, b, e, t = template(); s.T = Names(b, e, t); s.stacks, s.used, s.sizes, s.tools = {}, set(), set(), {}
        s.old_stacks, s.old_tools, s.std = set(), None, {}     # what an existing library already has
    def tool(s, width):
        """a trace width, named the way PCB386+ names them"""
        w = U(width)
        if w not in s.tools:
            nm = (' %.4f" width' if w % 100 == 0 else ' %.6f" width') % (w/1e6); q = nm; n = 1
            while (s.old_tools or {}).get(s.T.ix.get(q), w) != w: n += 1; q = nm + ' %d' % n
            s.tools[w] = s.T.add(q)
        return s.tools[w]
    def standard(s, name, width):
        """one of PCB386+'s own line widths; an older library may lack it"""
        i = s.T.add(name)
        if s.old_tools is not None and i not in s.old_tools: s.std[i] = width
        return i
    def tool_records(s): return b''.join(ch(0x2000, pk(i, w, 0)) for i, w in [*s.std.items(), *((i, w) for w, i in s.tools.items() if i not in (s.old_tools or {}))])
    def stack_records(s):
        return b''.join(ch(0xA001, ch(0x1003, pk(i, 0)) + b''.join(ch(0xB, pk(l, sx, sy, ox, oy, st, d, 0, g, 0, a)) for l, sx, sy, ox, oy, st, d, a, g in el) + ch(0xFFF)) for el, i in s.stacks.items() if el not in s.old_stacks)
    def drill_list(s, w):
        pr = {**{d: 0 for d in s.sizes}, **dict(zip(w[3::2], w[2::2]))}
        return ch(0x3FE1, pk(*w[:2], *[v for d in sorted(pr) for v in (pr[d], d)]))
    def file(s, kind, records):
        d = datetime.datetime.now(); mon = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[d.month-1]
        line = (('VERSION=v203 OrCAD PCB 32bit ' + kind).ljust(45) + '%02d-%s-%04d %02d:%02d:%02d' % (d.day, mon, d.year, d.hour, d.minute, d.second)).encode()
        data = s.schema + records + ch(0xFFF)
        return line.ljust(79) + s.head[79:] + bytes.fromhex('8aced0cd') + pk(0x8000, len(data)) + data + s.T.dump()
    def library(s, modules):
        CY = s.T.ix['Standard Courtyard']; DD = s.T.ix['Drill Diameter']; out = []; d = zlib.decompress(base64.b85decode(LIBFRAME)); i = 0; tool = False
        while i < len(d):
            t, n = struct.unpack_from('<II', d, i); w = [CY if v == 0xFFFFF1 else v for v in struct.unpack_from('<%dI' % (n//4), d, i+8)]; i += 8+n
            if t == 0xC: w[0] = w[10] = ORIGIN_X*1000000; w[2] = ZOOM; w[3] |= SHOW_DRILLS
            if t == 0x2000 and not tool: out.append(ch(0x2000, pk(CY, 1000, 0))); tool = True
            out.append(s.drill_list(w) if t == 0x3FE1 and w[1] & 0xFFFFFF == DD else ch(t, pk(*w)))
        return s.file('Library', b''.join(out) + s.tool_records() + s.stack_records() + b''.join(modules))
    def enlarge(s, old, keep):
        """start from an existing library. Its names keep their numbers, so the parts in keep are carried over byte for byte"""
        s.T = Names(*old.tables); s.head, s.schema = old.d[:0x54], old.schema; s.old_tools = {}; s.extra, s.same = [], {}; DD = s.T.add('Drill Diameter'); s.front = []
        kept = set().union(*[old.uses(i)[0] for i in keep]); gone = set().union(*[old.uses(i)[0] for i in range(len(old.parts)) if i not in keep])-kept
        gone -= {v for t, o, n in old.top if t == 0xC for v in old.w(o, n)}
        for t, o, n in old.top:
            w = old.w(o, n)
            if t in (0xA000, 0xFFF): continue
            if t == 0x2000: s.old_tools[w[0]] = w[1]
            if t == 0xA001:
                k = old.kids(o, o+n); i = old.w(*k[0][1:])[0]
                if i in gone and ' drill #' in old.names[i]: continue      # only the replaced parts used it
                s.used.add(old.names[i]); q = tuple(old.w(a, c) for x, a, c in k if x == 0xB); s.same.setdefault(q, i)
                if all(e[7] == e[9] == 0 for e in q):
                    el = tuple(e[:7]+(e[10], e[8]) for e in q)
                    if el not in s.stacks: s.stacks[el] = i; s.old_stacks.add(el)
            s.front.append(w if t == 0x3FE1 and w[1] & 0xFFFFFF == DD else old.d[o-8:o+n])
    def width_of(s, i):
        if i in s.old_tools: return s.old_tools[i]
        if i in s.std: return s.std[i]
        return next((w for w, j in s.tools.items() if j == i), None)
    def copy(s, src, i, name):
        """a part out of another library, or this one, under this name. The file's own table says which numbers stand for
        names, pad stacks and line widths; those are matched up here, everything else goes across as it is"""
        old, o, n = src.parts[i]; T = s.T
        def tool(j):
            if j not in src.tools: return T.add(src.names[j])
            w = src.tools[j]; nm = q = src.names[j]; k = 1
            while T.ix.get(q) is not None and s.width_of(T.ix[q]) not in (None, w[1]): k += 1; q = nm + ' %d' % k
            j = T.add(q)
            if s.width_of(j) is None: s.old_tools[j] = w[1]; s.extra.append(ch(0x2000, pk(j, *w[1:])))
            return j
        def stack(j):
            if j not in src.raw: raise Stop('%s uses a pad that is not in its library, so it cannot be copied.' % old)
            head, el = src.raw[j]; plain = all(e[7] == e[9] == 0 for e in el); e9 = tuple(e[:7]+(e[10], e[8]) for e in el); k = s.same.get(el)
            s.sizes |= {e[6] for e in el if e[6]}
            if k is None and plain: k = s.stacks.get(e9)
            if k is not None: return k
            nm = q = src.names[j]; m = 1
            while q in s.used: m += 1; q = nm + ' %d' % m
            s.used.add(q); k = s.same[el] = T.add(q); s.extra.append(ch(0xA001, ch(0x1003, pk(k, *head[1:])) + b''.join(ch(0xB, pk(*e)) for e in el) + ch(0xFFF)))
            if plain: s.stacks[e9] = k; s.old_stacks.add(e9)
            return k
        def walk(a, z):
            r = []
            for t, p, c in src.kids(a, z):
                if t in (0x8001, 0xA003): r.append(ch(t, walk(p, p+c))); continue
                w = list(src.w(p, c))
                if t != 0xFFF and t not in src.refs: raise Stop('%s holds something this program does not know, so it cannot be copied.' % old)
                for f, kind in src.refs.get(t, ()):
                    if f >= len(w) or not w[f]: continue
                    if t == 0x1000 and f in (0, 7, 14) and src.names[w[f]] == old: w[f] = T.add(name)
                    else: w[f] = stack(w[f]) if kind == 'pad' else tool(w[f]) if kind == 'line' else T.add(src.names[w[f]])
                if t == 6: s.sizes.add(w[0])
                r.append(ch(t, pk(*w)))
            return b''.join(r)
        return ch(0xA000, walk(o, o+n))
    def enlarged(s, modules):
        return s.file('Library', b''.join(q if isinstance(q, bytes) else s.drill_list(q) for q in s.front) + b''.join(s.extra) + s.tool_records() + s.stack_records() + b''.join(modules))

def build(text, name, today, turn, extra, origin, version, shop=None, kid=''):
    K = parse(text)
    if turn % 360: turned(K, turn)
    if K[0] not in ('module', 'footprint'): raise Refuse('not a KiCad footprint')
    kname = K[1].split(':')[-1]; notes = []
    pads, holes, slots, dropped, squared = read_pads(K)
    if not pads and not holes and not slots: raise Refuse('no pads')
    smt = 'smd' in (get(K, 'attr') or [])
    if smt or not pads: cx = cy = 0.0                       # KiCad's own origin = placement point
    else:
        xs = [p.x for p in pads]; ys = [p.y for p in pads]; cx, cy = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
    X0, Y0 = max(ORIGIN_X, origin)*1000000, origin*1000000
    X = lambda v: X0 + U(v-cx); Y = lambda v: Y0 + U(v-cy)
    alone = shop is None; shop = shop or Shop(); T = shop.T
    S1, SZ, SS, CY, ZB = [shop.standard(*k) for k in (('Standard Silk Screen', 8000), ('Standard Zone', 10000), ('Standard Zone Stripe Width', 20000), ('Standard Courtyard', 1000), ('Standard Zone Boundary', 10000))]

    silk, court, box, trace, edge, words, keep, far = [], [], [], [], [], [], [], []
    NAMES = {'F.SilkS': 'legend', 'B.SilkS': 'bottom legend', 'F.CrtYd': 'courtyard'}
    def pen(L, wd):                                         # KiCad layer -> OrCAD layer, tool, and where it goes
        if L == 'F.SilkS': return SILK, S1, silk
        if L == 'B.SilkS': return BSILK, S1, silk
        if L == 'F.CrtYd': return COMMENT, CY, court
        if L == 'Edge.Cuts': return ASSY, S1, edge
        return (FCU if L == 'F.Cu' else BCU), shop.tool(wd), trace
    def seg(L, a, c, wd=0):
        l, tool, dst = pen(L, wd); q = (X(a[0]), Y(a[1]), X(c[0]), Y(c[1]))
        if q[:2] == q[2:]: return
        dst.append(ch(0, pk(l, tool, *q, 0))); (box if L == 'F.CrtYd' else far).extend([q[:2], q[2:]])
    def arc(L, c, r, a0, sweep, wd=0):                      # degrees, atan2 sense, split so no piece exceeds 90
        l, tool, dst = pen(L, wd); n = max(1, int(math.ceil(abs(sweep)/90 - 1e-6)))
        pt = [(X(c[0]+r*math.cos(math.radians(a0+sweep*i/n))), Y(c[1]+r*math.sin(math.radians(a0+sweep*i/n)))) for i in range(n+1)]
        for p, q in zip(pt, pt[1:]):
            dst.append(ch(1, pk(l, tool, *p, *q, X(c[0]), Y(c[1]), U(r), 0)))
        (box if L == 'F.CrtYd' else far).extend(pt)
    def solid(L, boxes, style):
        """filled copper, as a pad with no mask or paste opening; it takes the number of the one pad it touches"""
        p = Pad(); x0, y0, x1, y1 = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)
        p.x, p.y, p.cu, p.L, p.drill, p.slot, p.style, p.extra, p.guard = (x0+x1)/2, (y0+y1)/2, [L], [L], 0.0, None, style, [], GUARD
        p.boxes = [(b[0]-p.x, b[1]-p.y, b[2]-p.x, b[3]-p.y) for b in boxes]
        near = {q.name for q in base_pads if L in q.cu or '*.Cu' in q.cu for c in q.boxes for b in boxes if c[0]+q.x < b[2] and c[2]+q.x > b[0] and c[1]+q.y < b[3] and c[3]+q.y > b[1]}
        p.name = near.pop() if len(near) == 1 else ''; pads.append(p)
    base_pads = list(pads)
    for e_ in K:                                            # anything on copper or the board edge that is not known here
        if not isinstance(e_, list) or not e_ or e_[0] in ('pad', 'zone', 'layer', 'fp_text', 'fp_text_box', 'fp_line', 'fp_rect', 'fp_circle', 'fp_poly', 'fp_arc', 'fp_curve'): continue
        L = (get(e_, 'layer') or get(e_, 'layers') or [''])[0]; hid = 'hide' in e_ or (get(e_, 'hide') or ['no'])[0] == 'yes'
        if e_[0] == 'property':
            if L.endswith('.Cu') and not hid: raise Refuse('copper lettering')
        elif L.endswith('.Cu') or L == 'Edge.Cuts': raise Refuse('%s on %s' % (str(e_[0]).replace('_', ' '), L))
        elif L in ('F.SilkS', 'B.SilkS'): dropped.add('%s on the legend' % str(e_[0]).replace('_', ' '))
    for e_ in K:
        if not isinstance(e_, list) or not e_ or e_[0] not in ('fp_line', 'fp_rect', 'fp_circle', 'fp_poly', 'fp_arc', 'fp_curve'): continue
        L = (get(e_, 'layer') or get(e_, 'layers') or [''])[0]; k = e_[0]; cu = L in ('F.Cu', 'B.Cu')
        if L not in ('F.SilkS', 'B.SilkS', 'F.CrtYd', 'Edge.Cuts') and not cu:
            what = {'F.Mask': 'mask shape', 'B.Mask': 'mask shape', 'F.Paste': 'paste shape', 'B.Paste': 'paste shape', 'F.Adhes': 'glue', 'B.Adhes': 'glue', 'B.CrtYd': 'bottom courtyard'}.get(L)
            if L.endswith('.Cu'): raise Refuse('copper drawn on ' + L)
            if what: dropped.add(what)
            continue                                        # KiCad's Fab, drawing and comment layers are not wanted
        wd = float((get(e_, 'width') or get(get(e_, 'stroke') or [], 'width') or ['0'])[0]); fl = (get(e_, 'fill') or [None])[0]
        full = cu and k in ('fp_rect', 'fp_circle', 'fp_poly') and (fl in ('solid', 'yes') or fl is None and k == 'fp_poly')
        if cu and fl in ('hatch', 'reverse_hatch', 'cross_hatch'): raise Refuse('hatched copper')
        if cu and (get(get(e_, 'stroke') or [], 'type') or ['solid'])[0] not in ('solid', 'default'): raise Refuse('dashed copper')
        if k == 'fp_rect' and float((get(e_, 'radius') or ['0'])[0]) > 0:
            if cu or L == 'Edge.Cuts': raise Refuse('rounded corners on ' + L)
            if L != 'F.CrtYd': dropped.add('rounded corners on the ' + NAMES[L])
        draw = not cu or wd > 0                             # a filled shape with no line width is only its inside
        if cu and not full and wd <= 0: raise Refuse('copper with no width')
        if k == 'fp_line': seg(L, xy(get(e_, 'start')), xy(get(e_, 'end')), wd)
        elif k == 'fp_rect':
            a, c = xy(get(e_, 'start')), xy(get(e_, 'end')); q = [a, (c[0], a[1]), c, (a[0], c[1])]
            if draw:
                for i in range(4): seg(L, q[i], q[(i+1) % 4], wd)
            if full: solid(L, [(min(a[0], c[0]), min(a[1], c[1]), max(a[0], c[0]), max(a[1], c[1]))], RECT)
        elif k == 'fp_poly':
            pts = get(e_, 'pts')
            if any(q[0] != 'xy' for q in pts):
                if cu or L == 'Edge.Cuts': raise Refuse('curved copper or cutout')
                dropped.add('curved ' + NAMES[L]); continue
            q = [xy(p[1:]) for p in pts]
            if draw:
                for i in range(len(q)): seg(L, q[i], q[(i+1) % len(q)], wd)
            if full:
                sl = slabs(q)
                if not sl: raise Refuse('custom-shaped copper')
                solid(L, sl, RECT)
        elif k == 'fp_circle':
            c, p = xy(get(e_, 'center')), xy(get(e_, 'end')); R_ = math.hypot(p[0]-c[0], p[1]-c[1])
            if full: solid(L, [(c[0]-R_-wd/2, c[1]-R_-wd/2, c[0]+R_+wd/2, c[1]+R_+wd/2)], OVAL)
            else: arc(L, c, R_, 0, 360, wd)
        elif k == 'fp_arc':
            if get(e_, 'mid'):
                a, m, c = xy(get(e_, 'start')), xy(get(e_, 'mid')), xy(get(e_, 'end'))
                D = 2*(a[0]*(m[1]-c[1]) + m[0]*(c[1]-a[1]) + c[0]*(a[1]-m[1]))
                if abs(D) < 1e-9: seg(L, a, c, wd); continue
                s = [p[0]**2+p[1]**2 for p in (a, m, c)]
                o = ((s[0]*(m[1]-c[1])+s[1]*(c[1]-a[1])+s[2]*(a[1]-m[1]))/D, (s[0]*(c[0]-m[0])+s[1]*(a[0]-c[0])+s[2]*(m[0]-a[0]))/D)
                th = [math.degrees(math.atan2(p[1]-o[1], p[0]-o[0])) for p in (a, m, c)]
                sw = (th[2]-th[0]) % 360
                if (th[1]-th[0]) % 360 > sw: sw -= 360
                arc(L, o, math.hypot(a[0]-o[0], a[1]-o[1]), th[0], sw, wd)
            else:                                           # 2020 format: start = center, end = start point, angle
                o, a = xy(get(e_, 'start')), xy(get(e_, 'end'))
                arc(L, o, math.hypot(a[0]-o[0], a[1]-o[1]), math.degrees(math.atan2(a[1]-o[1], a[0]-o[0])), float(get(e_, 'angle')[0]), wd)
        elif cu or L == 'Edge.Cuts': raise Refuse('curved copper or cutout')
        else: dropped.add('curved ' + NAMES[L])
    for x, y, w, h, ang, _ in slots:                        # a slot is its outline on the board edge layer
        l_, r_ = abs(w-h)/2, min(w, h)/2; ang += 0 if w > h else 90
        P_ = lambda u, v: tuple(a+b for a, b in zip((x, y), rot(u, v, ang)))
        for v in (-r_, r_): seg('Edge.Cuts', P_(-l_, v), P_(l_, v))
        arc('Edge.Cuts', P_(l_, 0), r_, -90-ang, 180); arc('Edge.Cuts', P_(-l_, 0), r_, 90-ang, 180)
    for e_ in K:
        if not isinstance(e_, list) or not e_: continue
        if e_[0] in ('fp_text', 'fp_text_box'):
            L = (get(e_, 'layer') or [''])[0]; tx = e_[2] if e_[0] == 'fp_text' and len(e_) > 2 else ''
            if L.endswith('.Cu'): raise Refuse('copper lettering')
            if L not in ('F.SilkS', 'B.SilkS') or e_[0] == 'fp_text' and e_[1] != 'user': continue
            if 'hide' in e_ or (get(e_, 'hide') or ['no'])[0] == 'yes' or not tx.strip() or '%' in tx or '${' in tx or tx.startswith('REF'): continue
            if L == 'B.SilkS' or e_[0] == 'fp_text_box' or not all(' ' <= q <= '~' for q in tx): dropped.add('lettering'); continue
            at = get(e_, 'at'); an = (float(at[2]) if len(at) > 2 and at[2] != 'unlocked' else 0.0) % 180
            ef = get(e_, 'effects') or []; hi = float((get(get(ef, 'font') or [], 'size') or ['1'])[0]); j = get(ef, 'justify') or []
            sh = len(tx)*hi*.45*(('left' in j)-('right' in j)); dx, dy = rot(sh, 0, an)
            words.append(ch(5, pk(T.add(tx), SILK, int(round(an*100)), S1, U(hi), X(float(at[0])+dx), Y(float(at[1])+dy)))); far.append((X(float(at[0])), Y(float(at[1]))))
        elif e_[0] == 'zone':
            ko = get(e_, 'keepout')
            if not ko: raise Refuse('filled copper area')
            Ls = [l for l in (get(e_, 'layers') or get(e_, 'layer') or []) if l.endswith('.Cu')]
            fr, bk = any(l in ('F.Cu', '*.Cu', 'F&B.Cu') for l in Ls), any(l in ('B.Cu', '*.Cu', 'F&B.Cu') for l in Ls)
            if not Ls: continue
            lay = FCU if fr and not bk and len(Ls) == 1 else BCU if bk and not fr and len(Ls) == 1 else ANY
            q = [(X(float(p[1])), Y(float(p[2]))) for p in get(get(e_, 'polygon') or [], 'pts') or [] if p[0] == 'xy']
            if len(q) < 3: dropped.add('curved keepout'); continue
            for what, zt in (('copperpour', 1), ('vias', 3), ('tracks', 5)):     # No Fill, No Through, No AutoRoute
                if (get(ko, what) or ['allowed'])[0] == 'not_allowed':
                    keep.append(ch(0xA003, ch(0xD, pk(zt, 0, SZ, 50000, ZB, 0, SZ, 0, 0, 0)) + b''.join(ch(0, pk(lay, ZB, *a, *b, 0)) for a, b in zip(q, q[1:]+q[:1]) if a != b) + ch(0xFFF)))
            far += q

    stacks, recs = shop.stacks, []
    order = lambda p: (0, int(p.name), '') if p.name.isdigit() else (1, 0, p.name)
    for p in sorted(pads, key=order):
        el = elements(p)
        if el not in stacks:
            f = el[0]; nm = ' %.4f  x  %.4f  %s  Pad  %.4f  drill #%s' % (mm(f[1]), mm(f[2]), '[]' if f[5] == RECT else '()', mm(f[6]), '#' if f[6] else '')
            if len(el) > 1 or f[7] or f[0] == BCU: nm += ' ' + kname[:24]      # special stacks carry the part name
            q = nm; n = 1
            while q in shop.used: n += 1; q = nm + ' %d' % n
            shop.used.add(q); stacks[el] = T.add(q)
        recs.append(ch(0xA, pk(stacks[el], T.add(p.name) if p.name else 0, 0, 0, X(p.x), Y(p.y), 0)))
    hrec = b''.join(ch(6, pk(DR(d), X(x), Y(y), 0)) for x, y, d in holes)

    drills = sorted({DR(p.drill) for p in pads if p.drill} | {DR(h[2]) for h in holes if h[2]})
    shop.sizes |= set(drills)
    extra = clean(extra)
    if kid: notes += origin_lines(kid, turn, version, extra) + ['KICAD LIBRARY, CC-BY-SA 4.0, CONVERTED']
    else:                                                   # a loose file: nothing to look it up by later, so no key
        notes += ['KICAD PART: ' + kname, 'KICAD LIBRARY%s, CC-BY-SA 4.0, CONVERTED' % (' ' + version if version else '')]
        if extra: notes.append(extra)
    if drills: notes.append('DRILL: ' + ', '.join('%.4f' % (d/1e6) for d in drills) + ' - MUST BE IN DRILL LIST')
    for q in sorted({(min(z[2:4]), max(z[2:4]), z[5]) for z in slots}): notes.append('SLOT: %.4f X %.4f ON ASSEMBLY%s' % (q[0]/25.4, q[1]/25.4, '' if q[2] else ', NO COPPER'))
    if squared: notes.append('ROUNDED PADS SQUARED')
    if turn % 360 and not kid: notes.append('TURNED %d DEG CCW FROM KICAD' % (turn % 360))
    for x in sorted(dropped): notes.append('NOT CONVERTED: ' + x.upper())
    notes.append('CONVERTED ' + (today or datetime.date.today()).isoformat())

    wrapped = []                                            # keep note lines short so they stay near the part
    for n in notes:
        while len(n) > 40:
            c = max(n.rfind(q, 8, 40) for q in ' _-,'); c = c+1 if c > 7 else 40
            gap = ' ' if n[c-1] == ' ' else ''; wrapped.append(n[:c].rstrip()); n = '  ' + gap + n[c:]
        wrapped.append(n)
    if not box:
        for p in pads:
            for q in p.boxes: box += [(X(p.x+q[0]), Y(p.y+q[1])), (X(p.x+q[2]), Y(p.y+q[3]))]
        box = box or [(X0-50000, Y0-50000), (X0+50000, Y0+50000)]
    y0, y1 = min(q[1] for q in box), max(q[1] for q in box); xm = (min(q[0] for q in box)+max(q[0] for q in box))//2
    ext = [v for p in pads for q in p.boxes for v in (X(p.x+q[0]), Y(p.y+q[1]))] + [v for x, y, d in holes for v in (X(x)-DR(d)//2, Y(y)-DR(d)//2)] + [v for q in far for v in q]
    ext_x = [X(p.x+q[i]) for p in pads for q in p.boxes for i in (0, 2)] + [X(x)+s*DR(d)//2 for x, y, d in holes for s in (-1, 1)]
    ext_y = [Y(p.y+q[i]) for p in pads for q in p.boxes for i in (1, 3)] + [Y(y)+s*DR(d)//2 for x, y, d in holes for s in (-1, 1)]
    low = min(ext + [min(q[0] for q in box), y0-47000-20000, xm-24000*len(name), xm-18000*max(map(len, wrapped))])
    mi = T.add(name); txt = lambda y: (xm, y, SILK, 0, S1, 40000)
    info = b''.join(ch(5, pk(T.add(n), ECO2, 0, CY, 30000, xm, y1+110000+45000*i)) for i, n in enumerate(wrapped))
    ts = T.add((today or datetime.datetime.now()).strftime('%a %b %d %H:%M:%S %Y'))
    vx = [q[0] for q in box+far] + ext_x; vy = [q[1] for q in box+far] + ext_y
    view = ((min(vx)+max(vx))//2, (min(vy)+max(vy))//2, ZOOM)                       # the part opens in the middle of the screen
    hdr = [mi, *txt(y0-47000), mi, *txt(y1+47000), mi, *txt(y1+110000), 3] + [0]*10 + [X0, Y0, ts, 0, 0, 0, 0, *view, 0]
    zone = lambda r: ch(0xA003, ch(0xD, pk(255, 0, SZ, 20000, CY, 0, SS, 0, 0, 0)) + b''.join(r) + ch(0xFFF))
    body = ch(0x1000, pk(*hdr)) + b''.join(recs) + info
    body += b''.join(words) + b''.join(trace)
    if silk: body += ch(0x8001, b''.join(silk) + ch(0xFFF))
    if edge: body += ch(0x8001, b''.join(edge) + ch(0xFFF))
    body += hrec + ch(0xF, pk(T.add('Origin'), X0, Y0, 15))
    if court: body += zone(court)
    body += b''.join(keep)
    module = ch(0xA000, body + ch(0xFFF))
    if not alone: return module, notes, drills, low
    tool = lambda i, wd: ch(0x2000, pk(i, wd, 0))
    top = tool(S1, 8000) + tool(SZ, 10000) + tool(SS, 20000) + shop.drill_list(list(struct.unpack('<%dI' % (len(shop.drill)//4), shop.drill))) + tool(CY, 1000) + (tool(ZB, 10000) if keep else b'')
    return shop.file('Module', top + shop.tool_records() + shop.stack_records() + module), notes, drills, low

VERSION = '1.0.2'
HISTORY = [                                                 # newest first
    ('Version 1.0.2', '2026-12-28', 'The OrCAD library... button on the left is now called OrCAD parts..., because it opens a single .FP part as well as a library.'),
    ('Version 1.0.1', '2026-12-27', 'Saving over a library that is already there asks whether to merge or overwrite, and says first what each would do.'),
    ('Version 1.0.0', '2026-12-27', 'First release. Refuses a few rare KiCad pads and shapes that came out wrong before. Reads lists saved any way Notepad does. Opens a library without the internet. Plain words instead of Python errors. Never replaces a part file unless told to.'),
    ('Test version 19', '2026-12-27', 'The picture is centered and sized on the body of the part: its pads and outline. Lettering and stray marks no longer push it off center. Compare lines up the two centers, and the two bodies together set the picture.'),
    ('Test version 18', '2026-12-26', 'Compare: stays on, in orange, with arrows to where each part came from, and shows added and missing silkscreen lines. Zoom holds still when flipping between parts. Opening a library asks what to do with parts already collected. Plainer words for parts that are not from KiCad.'),
    ('Test version 17', '2026-12-26', 'Parts from KiCad online, a KiCad zip or another OrCAD library. Compare, Revert to KiCad, Duplicate, Show changes, Undelete.'),
    ('Test version 16', '2026-12-26', 'A box that says what is going on during slow work.'),
    ('Test version 15', '2026-12-26', 'Search and sort on the right-hand list, remembered folders, .FP files of any part.'),
    ('Test version 14', '2026-12-26', 'Open, add to and update a library that is already there. A key on ECO 2 protects parts edited by hand.'),
    ('Test version 13', '2026-12-23', 'Every part opens at the same zoom, and starts at X = 2 inches.'),
    ('Before that', '2026-12-23', '1 to 12: the converter, parts lists, whole libraries, the search window.')]
def history(): return '\n\n'.join('%s   %s\n%s' % x for x in HISTORY)

# ------------------------------------------------------------------ remembered folders
HERE = os.path.dirname(os.path.abspath(__file__))
class Folders:
    """where the libraries are, and the working folder for lists and .FP files; kept from one run to the next"""
    FILE = 'KIC2ORC.INI'; WHAT = {'lib': 'LIBRARIES', 'work': 'WORK'}
    def __init__(s, work=None):
        s.d = {}
        for d in (HERE, os.path.expanduser('~')):
            try:
                with open(os.path.join(d, s.FILE), encoding='utf-8') as f: q = dict(x.strip().split('=', 1) for x in f if '=' in x)
                s.d = {k: q[v].strip() for k, v in s.WHAT.items() if v in q}; break
            except (OSError, UnicodeDecodeError): pass
        if work: s.d['work'] = os.path.abspath(work)
    def get(s, k): return s.d[k] if os.path.isdir(s.d.get(k, '')) else HERE
    def used(s, k, path):
        p = os.path.dirname(os.path.abspath(path))
        if s.d.get(k) == p: return
        s.d[k] = p
        for d in (HERE, os.path.expanduser('~')):
            try:
                with open(os.path.join(d, s.FILE), 'w', encoding='utf-8') as f: f.write(''.join('%s=%s\n' % (v, s.d[k]) for k, v in s.WHAT.items() if k in s.d))
                return
            except OSError: pass
def drill_file(): return next((p for p in ('DRILL.FP', os.path.join(HERE, 'DRILL.FP')) if os.path.isfile(p)), None)

# ------------------------------------------------------------------ library access
class Stop(Exception): pass

def kicad_file(path):
    try:
        with open(path, encoding='utf-8-sig') as f: return f.read()
    except OSError as e: raise Stop('Cannot read %s: %s' % (path, e.strerror))
    except ValueError: raise Stop('%s is not a KiCad footprint file.' % path)

class Local:
    """a downloaded KiCad zip, or a folder"""
    def __init__(s, path):
        if not os.path.exists(path): raise Stop('Not found: ' + path)
        m = re.findall(r'\d+\.\d+\.\d+', os.path.basename(os.path.abspath(path))); s.version = m[-1] if m else ''
        s.path = path; s.dir = os.path.isdir(path); s.names = None
        try: s.z = None if s.dir else zipfile.ZipFile(path)
        except (OSError, zipfile.BadZipFile): raise Stop('%s is not a zip file that can be read.' % os.path.basename(path))
    def title(s): return s.path
    def index(s):
        if s.names is None:
            if s.dir: s.names = [os.path.join(q, f) for q, _, fs in os.walk(s.path) for f in fs if f.endswith('.kicad_mod')]
            else: s.names = [n for n in s.z.namelist() if n.endswith('.kicad_mod')]
        return s.names
    def read(s, item):
        if s.dir: return kicad_file(item)
        try: return s.z.read(item).decode('utf-8-sig')
        except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError, zlib.error, EOFError, ValueError) as e: raise Stop('Cannot read %s out of the zip: %s' % (base(item), e))
    def fetch(s, wanted):
        w = {(folder(p).lower(), base(p).lower()): p for p in s.index()}
        return {k: (base(w[k_]), s.read(w[k_])) for k in wanted for k_ in [(k[0].lower(), k[1].lower())] if k_ in w}
    def near(s, fo): return [base(p) for p in s.index() if folder(p).lower() == fo.lower()]

class GitLab:
    """KiCad's own library site, one footprint at a time"""
    SITE = os.environ.get('KIC2ORC_SITE', 'https://gitlab.com')
    REPO = 'kicad/libraries/kicad-footprints'
    def __init__(s, version=None):
        s.api = s.SITE + '/api/v4/projects/' + urllib.parse.quote(s.REPO, safe='') + '/repository/'
        s.version = version or s.latest(); s.names = None
    def title(s): return 'KiCad library %s (gitlab.com)' % s.version
    def get(s, url):
        why = None
        for k in range(4):
            try:
                q = urllib.request.Request(url, headers={'User-Agent': 'kic2orc'})
                with urllib.request.urlopen(q, timeout=30) as f: return f.read().decode('utf-8')
            except urllib.error.HTTPError as e:
                if e.code == 404: return None
                why = 'the site answered %d' % e.code
                if e.code not in (429, 500, 502, 503, 504): break
            except http.client.HTTPException: why = 'the connection was cut off'
            except ValueError: why = 'the answer was not readable'
            except (urllib.error.URLError, OSError) as e: why = str(getattr(e, 'reason', e))
            if k < 3: time.sleep(2**k)
        raise Stop('Cannot reach KiCad\'s library: %s\nCheck the internet connection, or use a downloaded KiCad zip instead.' % why)
    PORTAL = "What came back is a web page, not KiCad's library. If this network has a sign-in page, open a browser and sign in first."
    def ask(s, url):
        """a list from the site; None if it is not there"""
        t = s.get(url)
        try: return None if t is None else json.loads(t)
        except ValueError: raise Stop(s.PORTAL)
    def latest(s):
        t = s.ask(s.api + 'tags?per_page=100') or []
        v = sorted(tuple(map(int, x['name'].split('.'))) for x in t if re.fullmatch(r'\d+\.\d+\.\d+', x['name']))
        if not v: raise Stop('Cannot tell which KiCad release is the latest. Give one with -v, for example -v 10.0.9')
        return '.'.join(map(str, v[-1]))
    def tree(s, path, page):
        q = {'ref': s.version, 'per_page': 100, 'page': page}
        q.update({'path': path} if path else {'recursive': 'true'})
        d = s.ask(s.api + 'tree?' + urllib.parse.urlencode(q))
        if d is None and not path: raise Stop('KiCad has no release named ' + s.version)
        d = d or []; return [x['path'] for x in d if x['path'].endswith('.kicad_mod')], len(d)
    def index(s):
        """all footprint names of this release; read once, then kept in a small text file"""
        if s.names is None:
            c = 'KICAD-%s.TXT' % s.version; names = None
            places = [os.path.join(d, c) for d in (HERE, '.', tempfile.gettempdir())]      # the first one that can be used
            for p in places:
                try:
                    with open(p, encoding='utf-8') as f: names = f.read().split('\n')
                except (OSError, UnicodeDecodeError): continue
                if len(names) > 1: break
            if names and len(names) > 1: s.names = names
            else:
                print('Reading the list of part names for KiCad %s, first time only...' % s.version); s.names = []; p = 1; more = True
                with ThreadPoolExecutor(6) as ex:
                    while more:
                        for names, n in ex.map(lambda k: s.tree('', k), range(p, p+12)):
                            s.names += names; more = more and n == 100
                        p += 12
                for q in places:
                    try:
                        with open(q, 'w', encoding='utf-8') as f: f.write('\n'.join(s.names))
                        break
                    except OSError: pass                        # only a shortcut for next time; carry on without it
        return s.names
    def read(s, item):
        t = s.get('%s/%s/-/raw/%s/%s' % (s.SITE, s.REPO, urllib.parse.quote(s.version), urllib.parse.quote(item)))
        if t and re.match(r'\s*<', t): raise Stop(s.PORTAL)
        return t
    def fetch(s, wanted):
        with ThreadPoolExecutor(4) as ex: got = list(ex.map(lambda k: s.read('%s.pretty/%s.kicad_mod' % k), wanted))
        if wanted and not any(got) and s.get(s.api + 'tree?' + urllib.parse.urlencode({'ref': s.version, 'per_page': 1})) is None:
            raise Stop('KiCad has no release named ' + s.version)
        return {k: (k[1], t) for k, t in zip(wanted, got) if t}
    def near(s, fo):
        out, p = [], 1
        while True:
            names, n = s.tree(fo + '.pretty', p); out += [base(x) for x in names]; p += 1
            if n < 100: return out

def base(p): return re.split(r'[\\/]', p)[-1][:-len('.kicad_mod')]
def folder(p):
    q = re.split(r'[\\/]', p); return q[-2].replace('.pretty', '') if len(q) > 1 else ''
def dos(n):
    n = (re.sub(r'[^A-Z0-9_-]', '', n.upper()) or 'PART')[:8]
    return n + '_' if re.fullmatch(r'CON|PRN|AUX|NUL|(COM|LPT)[0-9]', n) else n      # names DOS and Windows keep for themselves

def credit_file(folder):
    lic = os.path.join(folder, 'KICADLIC.TXT')
    if not os.path.exists(lic):
        try:
            with open(lic, 'w', newline='\r\n') as f: f.write(CREDIT)
        except OSError: pass

def read_list(path, full=False):
    """lines of:  ORCAD NAME | KICAD FOLDER:FOOTPRINT | TURN | NOTE      (# starts a comment)
    and optionally one line of:  VERSION | 10.0.9"""
    rows, bad, seen, version = [], [], {}, None
    try:
        with open(path, 'rb') as f: d = f.read()
    except OSError as e: raise Stop('Cannot read %s: %s' % (path, e.strerror))
    try: d = d.decode('utf-16' if d[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')      # Notepad saves lists in any of these ways
    except ValueError: d = d.decode('cp1252', 'replace')
    if '\0' in d: raise Stop('%s is not a parts list.' % os.path.basename(path))
    for n, line in enumerate(re.split('\r\n|\r|\n', d), 1):
        line = line.split('#')[0].strip()
        if not line: continue
        c = [x.strip() for x in line.split('|')] + ['', '']
        if c[0].upper() == 'VERSION': version = c[1] or None; continue
        if len(c) < 4 or not c[0] or ':' not in c[1]: bad.append('line %d: need  NAME | FOLDER:FOOTPRINT' % n); continue
        if c[2] not in ('', '0', '90', '180', '270'): bad.append('line %d: turn must be 0, 90, 180 or 270' % n); continue
        if bad_name(c[0]): bad.append('line %d: %s' % (n, bad_name(c[0]))); continue
        d = c[0].upper() if full else dos(c[0])
        if d in seen: bad.append('line %d: %s is already used on line %d%s' % (n, c[0], seen[d], '' if full else ' (file names stop at 8 characters)')); continue
        seen[d] = n; rows.append((c[0].upper(), c[1], int(c[2] or 0), c[3]))
    return rows, bad, version

def list_text(rows, version):
    """rows of (name, kid, turn, note); kid None is a special, and its note says why"""
    s = ['# PARTS LIST FOR KIC2ORC', '# ORCAD NAME | KICAD FOLDER:FOOTPRINT | TURN | NOTE FOR ECO 2', '# Footprints: KiCad libraries (CC-BY-SA 4.0), with thanks to the KiCad Library Team.', '']
    if version: s += ['VERSION | ' + version, '']
    q = [r for r in rows if r[1]]
    if q: a, b = max(len(r[0]) for r in q), max(len(r[1]) for r in q); s += ['%s | %s | %-3d | %s' % (r[0].ljust(a), r[1].ljust(b), r[2], r[3]) for r in q]
    q = [r for r in rows if not r[1]]
    if q: s += ['', '# Your own or edited by hand, so a list cannot make them:'] + ['#   %s  (%s)' % (r[0], r[3]) for r in q]
    return '\n'.join(x.rstrip() for x in s) + '\n'

# ------------------------------------------------------------------ changing a library that is already there
def read_library(path):
    try:
        with open(path, 'rb') as f: o = OrcadFile(f.read())
    except OSError as e: raise Stop('Cannot read %s: %s' % (path, e.strerror))
    except Stop as e: raise Stop('%s: %s' % (os.path.basename(path), e))
    if b'Library' not in o.d[:45]: raise Stop(os.path.basename(path) + ' is a single part, not a library.')
    if not o.sound(): raise Stop('%s: This file is damaged.' % os.path.basename(path))
    return o

def blank(): return OrcadFile(Shop().library([]))
class Copy:
    """one part to be carried across from another library file, under this name"""
    def __init__(s, name, file, i): s.name, s.file, s.i = name, file, i
def merge(old, plan, version):
    """a whole new library file from an old one. In the plan a number carries that old part over untouched, a Copy brings one
    in from another library, and (name, kid, text, turn, note) or (..., version) is made new"""
    names = [old.parts[p][0] if isinstance(p, int) else p.name if isinstance(p, Copy) else p[0] for p in plan]
    if len(set(names)) < len(names): raise Stop('Two parts have the same name.')
    shop = Shop(); keep = {p for p in plan if isinstance(p, int)}; shop.enlarge(old, keep); mods = []
    for p in plan:
        if isinstance(p, int): o, n = old.parts[p][1:]; mods.append(old.d[o-8:o+n]); continue
        if isinstance(p, Copy): mods.append(shop.copy(p.file, p.i, p.name)); continue
        try: mods.append(convert(p[2], p[0], turn=p[3], extra=p[4], version=p[5] if len(p) > 5 else version, shop=shop, kid=p[1])[0])
        except Refuse as e: raise Stop('%s: %s\nNothing was changed.' % (p[0], e))
    data = shop.enlarged(mods); new = OrcadFile(data); bad = [q[0] for q in new.parts] != names or new.names[:len(old.names)] != old.names
    for j, p in enumerate(plan):                            # read it back: every part carried over must be the same in every way
        if bad: break
        if isinstance(p, Copy): bad = p.file.meaning(p.i) != new.meaning(j)
        if not isinstance(p, int): continue
        (_, a, n), (_, b, m) = old.parts[p], new.parts[j]; st, tl = old.uses(p)
        bad = old.d[a:a+n] != new.d[b:b+m] or any(old.raw.get(i) != new.raw.get(i) for i in st) or any(old.tools.get(i) != new.tools.get(i) for i in tl)
    if bad or not new.findable(): raise Stop('The new library did not check out, so nothing was changed. Please report this.')
    return data, shop.sizes

def put(path, data, was=None):
    """write a file; one that is already there becomes .BAK first"""
    root = os.path.splitext(path)[0]; tmp, bak = root + '.NEW', root + '.BAK'
    try:
        if was is not None:
            with open(path, 'rb') as f:
                if f.read() != was: raise Stop('%s was changed by another program since it was opened here.\nOpen it again. Nothing was changed.' % os.path.basename(path))
        with open(tmp, 'wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())      # all of it on the disk before the old one moves
        if os.path.exists(path):
            os.replace(path, bak)
            try: os.replace(tmp, path)
            except OSError as e:
                try: os.replace(bak, path)
                except OSError: raise Stop('Cannot write %s: %s\nYour library is safe, but it is now called %s. Rename it back.' % (path, e.strerror, os.path.basename(bak)))
                raise
        else: os.replace(tmp, path)
    except OSError as e:
        try: os.remove(tmp)
        except OSError: pass
        raise Stop('Cannot write %s: %s\nIs it open in PCB386+? Nothing was changed.' % (path, e.strerror))

def left_alone(rows):
    """rows of (name, why): in words, what an update does not touch, and the reason"""
    own = [n for n, y in rows if y != EDITED]; ed = [n for n, y in rows if y == EDITED]; p = lambda k: '%d part%s not updated' % (k, '' if k == 1 else 's'); L = []
    if own: L.append('%s: not KiCad part%s' % (p(len(own)), '' if len(own) == 1 else 's'))
    if ed: L.append('%s: edited by hand, %s' % (p(len(ed)), ', '.join(ed[:6]) + (' and %d more' % (len(ed)-6) if len(ed) > 6 else '')))
    return L
def ids(kid): return tuple(x.strip() for x in kid.split(':', 1))
def remade(old, src, rows=None):
    """the plan for an update: every part with a good key is made again, every special stays"""
    rows = rows or old.rows(); got = src.fetch(sorted({ids(r[1]) for r in rows if r[1]})); lost = [r for r in rows if r[1] and ids(r[1]) not in got]
    if lost: raise Stop('KiCad %s does not have:\n%s\nNothing was changed.' % (src.version or 'library', '\n'.join('  %s  %s' % r[:2] for r in lost[:20])))
    return [(r[0], r[1], got[ids(r[1])][1], r[2], r[3]) if r[1] else r[4] for r in rows]

def update(path, lib, version):
    old = read_library(path); rows = old.rows(); n = sum(1 for r in rows if r[1])
    if not n: raise Stop('%s has no KiCad parts that can be updated.' % path)
    src = Local(lib) if lib else GitLab(version or old.release()); print('Using', src.title())
    data, sizes = merge(old, remade(old, src, rows), src.version); put(path, data, old.d); credit_file(os.path.dirname(path) or '.')
    print('%s\n  %d part%s updated from KiCad %s' % (path, n, 's'*(n != 1), src.version)); [print('  ' + x) for x in left_alone([(r[0], r[3]) for r in rows if not r[1]])]; print('The old one is now .BAK')
    return 0

def n_parts(n): return '%d part%s' % (n, '' if n == 1 else 's')

def add_to(path, new, version, yes, bad=()):
    """new parts into a library that is already there; nothing else in it changes"""
    old = read_library(path); rows = old.rows(); at = {r[0]: i for i, r in enumerate(rows)}; plan = list(range(len(rows))); bad = list(bad); made = []
    for p in new:
        i = at.get(p[0])
        if i is None: plan.append(p)
        elif not rows[i][1]: bad.append('%s: that name is taken by a part that is %s. Give the new one another name' % (p[0], rows[i][3])); continue
        elif not yes: bad.append('%s: already in the library. Add -y to replace it' % p[0]); continue
        else: plan[i] = p
        try: convert(p[2], p[0], turn=p[3])
        except Refuse as e:
            bad.append('%s: %s' % (p[0], e)); plan = [i if q is p else q for q in plan]; plan = [q for q in plan if q is not None]; continue
        made.append(p[0])
    if made: data, sizes = merge(old, plan, version); put(path, data, old.d); credit_file(os.path.dirname(path) or '.')
    print('%d part%s added to %s%s' % (len(made), 's'*(len(made) != 1), path, ': ' + ', '.join(made) + '\nThe old one is now .BAK' if made else ''))
    if bad: print('\nNOT ADDED:'); [print('  ' + b) for b in bad]
    return 1 if bad else 0

def batch(path, lib, outdir, version, mlb, yes, into=None):
    if not os.path.isfile(path): raise Stop('List not found: ' + path)
    gone = None
    if mlb:
        d, q = os.path.split(mlb); q = q[:-4] if q.lower().endswith('.mlb') else q
        if dos(q) != q.upper(): raise Stop('%s cannot be a DOS file name: 8 letters, digits, - or _ at most. For example:  -b %s' % (q or 'That', dos(q)))
        outdir = d or outdir; mlb = os.path.join(outdir, dos(q) + '.MLB')
        if os.path.exists(mlb):
            gone = read_library(mlb); own = [r[0] for r in gone.rows() if not r[1]]; n = '%s already exists, with %s' % (mlb, n_parts(len(gone.parts)))
            n += (', %d of them your own or edited by hand.' % len(own)) if own else '.'
            if not yes: raise Stop(n + '\nTo merge these parts into it:  -a %s\nTo overwrite all of it, add -y.' % os.path.basename(mlb))
    if into: read_library(into)
    rows, bad, v = read_list(path, bool(mlb or into)); src = Local(lib) if lib else GitLab(version or v)
    print('Using', src.title())
    want = [tuple(x.strip() for x in k.split(':', 1)) for _, k, _, _ in rows]; got = src.fetch(sorted(set(want)))
    os.makedirs(outdir, exist_ok=True); made, drills = 0, {}
    shop = Shop() if mlb else None; modules, new = [], []
    for (name, kid, turn, note), k in zip(rows, want):
        if k not in got:
            w = re.split(r'[_-]', k[1].lower()); near = sorted(src.near(k[0]), key=lambda b: (-len(os.path.commonprefix([b.lower(), k[1].lower()])), len(b)))
            near = [b for b in near if b.lower().startswith(w[0])][:3]
            bad.append('%s: KiCad has no %s%s' % (name, kid, '   maybe: ' + ', '.join(near) if near else '')); continue
        full, text = got[k]; kid = k[0]+':'+full
        if into: new.append((name, kid, text, turn, note)); continue
        fp = os.path.join(outdir, dos(name) + '.FP')
        if not mlb and os.path.exists(fp) and not yes: bad.append('%s: %s is already there. Add -y to replace it' % (name, fp)); continue
        try: data, notes, dr = convert(text, name, turn=turn, extra=note, version=src.version, shop=shop, kid=kid)
        except Refuse as e: bad.append('%s: %s' % (name, e)); continue
        if mlb: modules.append(data)
        else:
            with open(fp, 'wb') as f: f.write(data)
        print('  %-12s %-58s%s' % (name if mlb else dos(name) + '.FP', full, ' turned %d' % turn if turn else '')); made += 1
        for x in notes:
            if x.startswith('NOT CONVERTED'): print('  %-12s   left out: %s' % ('', x[15:].lower()))
        for d in dr: drills.setdefault(d, []).append(name)
    if into: return add_to(into, new, src.version, yes, bad)
    if made: credit_file(outdir)
    if mlb and made:
        put(mlb, shop.library(modules), gone.d if gone else None)
        if gone: print('\n' + n + '\nIt was overwritten. The old one is kept as .BAK')
    print('\n%d of %d parts made%s' % (made, made + len(bad), ', all in ' + mlb if mlb and made else ''))
    if mlb and drills: print('  Drills added to the library: ' + ', '.join('%.4f"' % (d/1e6) for d in sorted(drills)))
    for d in sorted(drills):
        if not mlb and d not in TABLE: print('  Make sure drill %.4f" is in the PCB386+ drill list (%s)' % (d/1e6, ', '.join(drills[d][:4])))
    if bad: print('\nNOT MADE:'); [print('  ' + b) for b in bad]
    return 1 if bad else 0

# ------------------------------------------------------------------ the window
class OrcadFile:
    """reads a PCB386+ v203 library (.MLB) or part (.FP)"""
    def __init__(s, data):
        bad = Stop('This is not a PCB386+ v203 library or part file.')
        if data[:12] != b'VERSION=v203' or data[84:88] != bytes.fromhex('8aced0cd'): raise bad
        try: s.load(data)
        except (struct.error, IndexError, KeyError): raise Stop('This file is damaged or cut short.')
    def load(s, d):
        s.d = d; u = lambda o: struct.unpack_from('<I', d, o)[0]; end = 0x60+u(0x5C); sub = {t: (o, n) for t, o, n in s.kids(end+8, len(d))}
        n = u(sub[0xFC1][0]); t0 = sub[0xFC2][0]; s.names = []
        for i in range(n):
            o = t0+u(sub[0xFC1][0]+8+16*i); s.names.append(d[o+1:o+1+d[o]].decode('latin1') if i else '')
        a, c = sub[0xFC1]; b = sub[0xFC3]; s.tables = d[b[0]:b[0]+1024], d[a+4:a+4+16*n], d[t0:t0+sub[0xFC2][1]]; s.schema = d[0x60:0x68+u(0x64)]
        s.refs = {}; cur = None                             # which field of which record is a name, a pad stack or a line width
        for v in struct.unpack_from('<%dI' % (u(0x64)//4), d, 0x68):
            if v >> 24 == 0 and 0x4000 <= v < 0x7000: cur = s.refs.setdefault(v & ~0x4000, []); f = -1; continue
            if cur is not None and v >> 24 in (0xBC, 0xBE):
                q = s.names[v & 0xFFFFFF]; cur.append((f, 'pad' if q == 'Pad Symbol' else 'line' if 'Copper Tool' in q or 'Stripe Width' in q else 'name'))
            f = f+1 if cur is not None else 0
        s.raw, s.tools = {}, {}
        s.stacks, s.width, s.parts, s.drills = {}, {}, [], []; s.top = s.kids(0x68+u(0x64), end)
        for t, o, n in s.top:
            if t == 0x2000: w = s.w(o, n); s.width[w[0]] = mm(w[1]); s.tools[w[0]] = w
            elif t == 0xA001:
                k = s.kids(o, o+n); h = s.w(*k[0][1:]); s.stacks[h[0]] = [s.w(a, c) for x, a, c in k if x == 0xB]; s.raw[h[0]] = h, tuple(s.stacks[h[0]])
            elif t == 0xA000: s.parts.append((s.names[s.w(o+8, 4)[0]], o, n))
    def kids(s, o, e):
        r = []
        while o < e:
            t, n = struct.unpack_from('<II', s.d, o); r.append((t, o+8, n)); o += 8+n
            if o > len(s.d): raise IndexError
        return r
    def w(s, o, n): return struct.unpack_from('<%di' % (n//4), s.d, o)
    def uses(s, i):
        """the pad stacks and line widths one part needs"""
        st, tl = set(), set()
        def walk(a, z):
            for t, p, c in s.kids(a, z):
                if t in (0x8001, 0xA003): walk(p, p+c); continue
                w = s.w(p, c)
                for f, kind in s.refs.get(t, ()):
                    if f < len(w) and w[f]: {'pad': st, 'line': tl, 'name': set()}[kind].add(w[f])
        walk(*[s.parts[i][1]+q for q in (0, s.parts[i][2])]); return st, tl
    def meaning(s, i):
        """one part with every number that stands for something replaced by what it stands for; two equal parts give the same"""
        name, o, n = s.parts[i]
        def walk(a, z):
            r = []
            for t, p, c in s.kids(a, z):
                if t in (0x8001, 0xA003): r.append((t, walk(p, p+c))); continue
                w = list(s.w(p, c))
                for f, kind in s.refs.get(t, ()):
                    if f < len(w) and w[f]: w[f] = s.raw[w[f]][1] if kind == 'pad' else s.tools[w[f]][1:] if kind == 'line' and w[f] in s.tools else (None if t == 0x1000 and f in (0, 7, 14) and s.names[w[f]] == name else s.names[w[f]])
                r.append((t, tuple(w)))
            return tuple(r)
        return walk(o, o+n)
    def rows(s):
        """the parts list this library was made from: (name, kid, turn, note, number); a special has kid None and the reason as its note"""
        r = []; s.made = []; s.ver_at = {}
        for i, (name, o, n) in enumerate(s.parts):
            q = origin_read(s.eco2(i))
            if isinstance(q, str): r.append((name, None, 0, q, i))
            else: r.append((name, q[0], q[1], q[3], i)); s.made.append(q[2]); s.ver_at[i] = q[2]
        return r
    def single(s, i):
        """one part as an .FP file, the way PCB386+ exports it: its own records untouched, and all the library's names"""
        st, tl = s.uses(i); _, o, n = s.parts[i]; dd = s.names.index('Drill Diameter') if 'Drill Diameter' in s.names else -1; q = []
        for t, a, c in s.top:
            w = s.w(a, c)
            if t == 0x2000 and w[0] in tl or t == 0x3FE1 and w[1] & 0xFFFFFF == dd or t == 0xA001 and s.w(s.kids(a, a+c)[0][1], 4)[0] in st or t == 0xA000 and a == o: q.append(s.d[a-8:a+c])
        shop = Shop(); shop.T = Names(*s.tables); shop.head, shop.schema = s.d[:0x54], s.schema
        data = shop.file('Module', b''.join(q)); new = OrcadFile(data)
        if len(new.parts) != 1 or new.names != s.names or new.d[new.parts[0][1]:sum(new.parts[0][1:])] != s.d[o:o+n]: raise Stop('The part did not check out, so it was not saved. Please report this.')
        return data
    def eco2(s, i): _, o, n = s.parts[i]; return [s.names[w[0]] for t, a, c in s.kids(o, o+n) if t == 5 for w in [s.w(a, c)] if w[1] == ECO2]
    def sound(s):
        """can every part be read all the way through?"""
        try:
            s.rows()
            for i in range(len(s.parts)): s.part(i); s.meaning(i); s.uses(i)
            Shop().enlarge(s, set(range(len(s.parts))))
            return True
        except (IndexError, KeyError, ValueError, TypeError, OverflowError, struct.error, RecursionError): return False
    def made_from(s, i): return s.ver_at.get(i, '')
    def release(s):
        """the KiCad release most of its parts came from"""
        s.rows(); v = [x for x in s.made if x]; return max(sorted(set(v)), key=v.count) if v else None
    def findable(s):
        """can PCB386+ look up every name? it walks one chain, highest hash first, and stops once past the place"""
        b = struct.unpack('<256I', s.tables[0]); e = [struct.unpack_from('<4I', s.tables[1], 16*i) for i in range(len(s.names))]; n = 0
        for j in b:
            last = 1 << 32
            while j:
                if j >= len(e) or e[j][2] > last or n > len(e): return False
                last = e[j][2]; j = e[j][0]; n += 1
        return n == len(e)-1
    def part(s, i):
        """everything drawn in one part, in mm, Y down"""
        name, o, n = s.parts[i]; P = {k: [] for k in ('pads', 'holes', 'lines', 'words', 'keep', 'drills', 'notes')}; P.update(name=name, at=None, body=None)
        def walk(a, z, zone=0):
            zt = 255
            for t, p, c in s.kids(a, z):
                if t in (0x8001, 0xA003): walk(p, p+c); continue
                w = s.w(p, c)
                if t == 0xD: zt = w[0]
                elif t == 0xA:
                    an = (w[3]/100) % 360; B, W = [], []; q = s.stacks.get(w[0], [])
                    for e in q:
                        c0, c1 = rot(mm(e[3]), mm(e[4]), an); sx, sy = mm(e[1])/2, mm(e[2])/2
                        tilt = (an,) if an % 90 else ()         # not square to the grid: keep its own size and angle
                        if not tilt and round(an/90) % 2: sx, sy = sy, sx
                        if e[0] in (ALLCU, FCU, BCU, 0x40000001): B.append((mm(w[4])+c0-sx, mm(w[5])+c1-sy, mm(w[4])+c0+sx, mm(w[5])+c1+sy, e[5], e[0]) + tilt)
                        elif e[0] in (PASTE, BPASTE): W.append((mm(w[4])+c0-sx, mm(w[5])+c1-sy, mm(w[4])+c0+sx, mm(w[5])+c1+sy))
                    dr = max([mm(e[6]) for e in q] or [0])
                    if B or W: P['pads'].append((s.names[w[1]] if w[1] else '', mm(w[4]), mm(w[5]), B, dr, bool(B) and all(b[5] == BCU for b in B), W))
                    P['drills'] += [e[6] for e in q if e[6]]
                elif t == 6: P['holes'].append((mm(w[1]), mm(w[2]), mm(w[0]))); P['drills'].append(w[0])
                elif t == 5: P['words'].append((w[1], s.names[w[0]], mm(w[5]), mm(w[6]), mm(w[4]), w[2]/100))
                elif t in (0, 1, 0xE, 8):
                    if t == 0: l = [(mm(w[2]), mm(w[3])), (mm(w[4]), mm(w[5]))]
                    elif t == 1:
                        c = w[6:8]; a0 = math.atan2(w[3]-c[1], w[2]-c[0]); sw = (math.atan2(w[5]-c[1], w[4]-c[0])-a0+math.pi) % (2*math.pi)-math.pi
                        l = [(mm(c[0]+w[8]*math.cos(a0+sw*i/12)), mm(c[1]+w[8]*math.sin(a0+sw*i/12))) for i in range(13)]
                    elif t == 0xE: l = [(mm(w[2]+w[4]*math.cos(math.pi*i/24)), mm(w[3]+w[4]*math.sin(math.pi*i/24))) for i in range(49)]
                    else: x, y, q = mm(w[4]), mm(w[5]), mm(w[3]); l = [(x-q, y), (x+q, y), (x, y), (x, y-q), (x, y+q)]
                    if zt == 255: P['lines'].append((w[0], l, s.width.get(w[2] if t == 8 else w[1], .2)))
                    else: P['keep'].append(l)
        walk(o, o+n)
        h = s.w(o+8, 172); P['at'] = (mm(h[32]), mm(h[33]))          # the center; the bookmark named Origin is often left behind
        P['drills'] = sorted(set(P['drills'])); return P

def spun(P, deg):
    """the same picture, turned counterclockwise about its origin; for looking only"""
    if not deg % 360: return P
    ox, oy = P['at']; t = lambda x, y: tuple(a+b for a, b in zip((ox, oy), rot(x-ox, y-oy, deg)))
    def bx(b):
        if len(b) > 6: (a, c), u, v = t((b[0]+b[2])/2, (b[1]+b[3])/2), (b[2]-b[0])/2, (b[3]-b[1])/2; return (a-u, c-v, a+u, c+v, b[4], b[5], b[6]+deg)
        (a, c), (e, f) = t(b[0], b[1]), t(b[2], b[3]); return (min(a, e), min(c, f), max(a, e), max(c, f)) + tuple(b[4:])
    Q = dict(P); Q['pads'] = [(p[0], *t(p[1], p[2]), [bx(b) for b in p[3]], p[4], p[5], [bx(b) for b in p[6]]) for p in P['pads']]
    Q['holes'] = [(*t(h[0], h[1]), h[2]) for h in P['holes']]; Q['lines'] = [(L, [t(*q) for q in l], w) for L, l, w in P['lines']]; Q['keep'] = [[t(*q) for q in l] for l in P['keep']]
    Q['words'] = [(L, x, *t(a, b), h, (an+deg) % 180) for L, x, a, b, h, an in P['words']]; return Q

def picture(text, turn, kid='', note='', version=''):
    """what PCB386+ will get, read back from the converted part"""
    data, notes, drills = convert(text, 'PART', turn=turn, extra=note, version=version, kid=kid); P = OrcadFile(data).part(0); P['notes'] = notes; P['drills'] = drills
    K = parse(text)
    if turn % 360: turned(K, turn)
    F = []
    for e in K:
        if isinstance(e, list) and e and e[0] in ('fp_line', 'fp_rect', 'fp_circle', 'fp_poly', 'fp_arc') and (get(e, 'layer') or [''])[0] == 'F.Fab':
            if e[0] == 'fp_circle':
                c, q = xy(get(e, 'center')), xy(get(e, 'end')); r = math.hypot(c[0]-q[0], c[1]-q[1]); F += [(c[0]-r, c[1]-r), (c[0]+r, c[1]+r)]
            elif e[0] == 'fp_poly': F += [xy(q[1:]) for q in get(e, 'pts') if q[0] == 'xy']
            elif e[0] != 'fp_arc' or get(e, 'mid'): F += [xy(get(e, k)) for k in ('start', 'mid', 'end') if get(e, k)]
    P['body'] = (max(p[0] for p in F)-min(p[0] for p in F), max(p[1] for p in F)-min(p[1] for p in F)) if F else None
    return P

def facts(P):
    s = ['%d pad%s' % (len(P['pads']), '' if len(P['pads']) == 1 else 's')]; q = P['pads']
    if [p for p in q if p[3]]:
        q = [p for p in q if p[3]]; f = lambda p: tuple(round(v, 2) for v in (max(b[2] for b in p[3])-min(b[0] for b in p[3]), max(b[3] for b in p[3])-min(b[1] for b in p[3])))
        z = {tuple(sorted(f(p))) for p in q}
        s.append('pad %.2f x %.2f mm' % f(q[0]) if len(z) == 1 else '%d pad sizes' % len(z))
    q = [p for p in q if p[3]]; d = [math.hypot(a[1]-b[1], a[2]-b[2]) for i, a in enumerate(q) for b in q[:i] if a[0] != b[0]]; d = [v for v in d if v > .01]
    if d: s.append('nearest pins %.2f mm apart' % min(d))
    if P['body']: s.append('body %.1f x %.1f mm' % P['body'])
    if P['drills']: s.append('drill ' + ', '.join('%.4f"' % (v/1e6) for v in P['drills']))
    s = ',  '.join(s); x = [n for n in P['notes'] if n.startswith(('SLOT', 'NOT CONVERTED'))]
    return s + ''.join('\n' + n.capitalize() for n in x)

def suggest(k):
    """a short OrCAD name to start from"""
    m = re.match(r'(R|C|L|D|LED|CP|Fuse)_(\d{4})_', k)
    if m: return ('F' if m.group(1) == 'Fuse' else m.group(1)) + m.group(2)
    m = re.match(r'Pin(Header|Socket)_(\d)x(\d+)_P2\.54mm_(V|H)', k)
    if m: return '%s%sX%d%s' % ('HDR' if m.group(1) == 'Header' else 'SKT', m.group(2), int(m.group(3)), 'R' if m.group(4) == 'H' else '')
    q = k.split('_'); return (q[1] if len(q) > 1 and q[0] in ('D', 'L', 'C', 'R', 'CP', 'LED', 'Crystal', 'SW') else q[0]).upper()[:16]

def find(names, words):
    w = [y for x in words for y in x.lower().split('*') if y]; q = ' '.join(w)
    if not w: return sorted(names, key=lambda p: (folder(p).lower(), base(p).lower()))      # nothing typed, or just *: all of them
    h = [p for p in names if all(x in (folder(p)+' '+base(p)).lower() for x in w)]
    return sorted(h, key=lambda p: (base(p).lower() != q, not base(p).lower().startswith(q), len(base(p)), p))

class Row:
    """one line of the right-hand list. old = its number in the open library; copy = (file, number) when it came from another one;
    state says what the next save will do to it, and back is how it was, for Undo"""
    def __init__(s, name, kid=None, turn=0, note='', old=None, copy=None, state='', text=None, ver='', hint=None):
        s.name, s.kid, s.turn, s.note, s.old, s.copy, s.state, s.text, s.ver, s.hint, s.back = name, kid, turn, note, old, copy, state, text, ver, hint, None
    def key(s): return s.name, s.kid, s.turn, s.note
    def change(s, state, name, kid, turn, note, text, ver):
        """made again from KiCad at the next save"""
        if s.old is not None and s.back is None: s.back = (s.name, s.kid, s.turn, s.note, s.text, s.ver, s.hint)
        s.name, s.kid, s.turn, s.note, s.text, s.ver, s.copy = name, kid, turn, note, text, ver, None; s.state = state if s.old is not None else 'NEW'
    def undo(s):
        if s.back: s.name, s.kid, s.turn, s.note, s.text, s.ver, s.hint = s.back; s.back = None
        s.state = ''
    def plan(s):
        """what merge needs to know about it"""
        if s.copy: return Copy(s.name, *s.copy)
        return s.old if s.old is not None and s.state in ('', 'DELETE') else (s.name, s.kid, s.text, s.turn, s.note, s.ver)
    def what(s): return s.kid.split(':', 1)[1] if s.kid else s.note

def lib_rows(o, state='', copy=False):
    r = []
    for name, kid, turn, note, i in o.rows():
        r.append(Row(name, kid, turn, note, None if copy else i, (o, i) if copy else None, state, ver=o.made_from(i), hint=None if kid else origin_read(o.eco2(i), True)))
    return r

# ------------------------------------------------------------------ comparing two parts
def corners(b):
    """a pad (x0, y0, x1, y1, style, layer[, angle]) as a polygon"""
    x0, y0, x1, y1 = b[:4]; mx, my, u, v = (x0+x1)/2, (y0+y1)/2, (x1-x0)/2, (y1-y0)/2; r = min(u, v)
    if b[4] == OVAL: p = [(sx*(u-r)+r*math.cos(t), sy*(v-r)+r*math.sin(t)) for i in range(32) for t in [math.pi*(i+.5)/16] for sx, sy in [(1 if math.cos(t) > 0 else -1, 1 if math.sin(t) > 0 else -1)]]
    else: p = [(u, v), (-u, v), (-u, -v), (u, -v)]
    if len(b) > 6: p = [rot(x, y, b[6]) for x, y in p]
    return [(mx+x, my+y) for x, y in p]
def common(p, q):
    """the part two convex shapes share"""
    area = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(q, q[1:]+q[:1]))
    if area < 0: q = q[::-1]
    for a, b in zip(q, q[1:]+q[:1]):
        side = lambda c: (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); out = []
        for c, d in zip(p, p[1:]+p[:1]):
            s, t = side(c), side(d)
            if s >= 0: out.append(c)
            if (s > 0 > t) or (s < 0 < t): k = s/(s-t); out.append((c[0]+(d[0]-c[0])*k, c[1]+(d[1]-c[1])*k))
        p = out
        if len(p) < 3: return []
    return p
def shifted(P, dx, dy):
    b = lambda q: (q[0]+dx, q[1]+dy, q[2]+dx, q[3]+dy) + tuple(q[4:]); Q = dict(P); Q['at'] = (P['at'][0]+dx, P['at'][1]+dy)
    Q['pads'] = [(p[0], p[1]+dx, p[2]+dy, [b(x) for x in p[3]], p[4], p[5], [b(x) for x in p[6]]) for p in P['pads']]; Q['holes'] = [(x+dx, y+dy, d) for x, y, d in P['holes']]
    Q['lines'] = [(L, [(x+dx, y+dy) for x, y in l], w) for L, l, w in P['lines']]; return Q
def body_box(*parts):
    """what the picture is centered and sized on: pads and part outline. Lettering, labels and stray marks don't count"""
    box = lambda q: (min(x for x, _ in q), min(y for _, y in q), max(x for x, _ in q), max(y for _, y in q)); size = lambda b: max(b[2]-b[0], b[3]-b[1]); T = []
    for P in parts:
        q = [c for p in P['pads'] for b in p[3]+p[6] for c in corners(tuple(b) if len(b) > 4 else tuple(b)+(0, 0))] + [c for x, y, d in P['holes'] for c in ((x-d/2, y-d/2), (x+d/2, y+d/2))]
        o = [c for L, l, _ in P['lines'] if L in (COMMENT, ASSY) for c in l]
        if not any(L == COMMENT for L, _, _ in P['lines']):          # an older part: its outline is the silkscreen
            G = []
            for l in [l for L, l, _ in P['lines'] if L in (SILK, BSILK) and l]:      # lines that touch belong together
                near = [g for g in G if any(math.hypot(a[0]-b[0], a[1]-b[1]) < .3 for e in g for a in (e[0], e[-1]) for b in (l[0], l[-1]))]
                G = [g for g in G if g not in near] + [[l] + [e for g in near for e in g]]
            G = [[c for e in g for c in e] for g in G]; big = max([size(box(g)) for g in G] or [0]); G = [c for g in G if size(box(g)) > .3*big for c in g]
            if G: b = box(G); o += G if min(b[2]-b[0], b[3]-b[1]) > .1 or not q else []       # one bar by itself is a mark
        T += q + o or [c for _, l, _ in P['lines'] for c in l] + [t[2:4] for t in P['words']]
    return box(T or [(0, 0)])
def measures(P):
    """the numbers a comparison lists: label -> (text, values to compare)"""
    q = [p for p in P['pads'] if p[3]]; R = {}; box = lambda p: (min(b[0] for b in p[3]), min(b[1] for b in p[3]), max(b[2] for b in p[3]), max(b[3] for b in p[3]))
    R['Pads'] = (str(len(q)), (len(q),))
    z = {}
    for p in q: b = box(p); k = (round(b[2]-b[0], 2), round(b[3]-b[1], 2)); z[k] = z.get(k, 0)+1
    t = sorted(z.items(), key=lambda v: (-v[1], v[0]))
    R['Pad size'] = (('%.2f x %.2f' % t[0][0] if len(t) == 1 else ',  '.join('%d of %.2f x %.2f' % (n, *k) for k, n in t[:3]) + (',  ...' if len(t) > 3 else '')) if t else 'none', tuple(v for k, n in t for v in (*k, n)))
    c = [((b[0]+b[2])/2, (b[1]+b[3])/2) for p in q for b in [box(p)]]
    d = [math.hypot(a[0]-b[0], a[1]-b[1]) for i, a in enumerate(c) for j, b in enumerate(c[:i]) if q[i][0] != q[j][0]]; d = [v for v in d if v > .01]
    R['Pitch'] = ('%.2f' % min(d), (min(d),)) if d else ('none', ())
    if c:
        x0, x1, y0, y1 = min(v[0] for v in c), max(v[0] for v in c), min(v[1] for v in c), max(v[1] for v in c)
        R['Rows apart'] = ('%.2f across, %.2f down' % (x1-x0, y1-y0), (x1-x0, y1-y0))
    o = [v for L, l, w in P['lines'] if L == COMMENT for v in l]
    R['Outline'] = ('%.2f x %.2f' % (max(v[0] for v in o)-min(v[0] for v in o), max(v[1] for v in o)-min(v[1] for v in o)), (max(v[0] for v in o)-min(v[0] for v in o), max(v[1] for v in o)-min(v[1] for v in o))) if o else ('none', ())
    R['Drill'] = (', '.join('%.4f"' % (v/1e6) for v in P['drills']) or 'none', tuple(v/1e4 for v in P['drills']))
    if c:
        ax, ay = P['at']; one = next((v for p, v in zip(q, c) if p[0] == '1'), None); mx, my = (x0+x1)/2, (y0+y1)/2
        if one:
            e = lambda v, half, lo, hi: lo if v < -.2*half-.01 else hi if v > .2*half+.01 else ''
            w = ' '.join(x for x in (e(one[1]-my, (y1-y0)/2, 'top', 'bottom'), e(one[0]-mx, (x1-x0)/2, 'left', 'right')) if x) or 'middle'
            R['Pin 1'] = (w, (w,))
        else: R['Pin 1'] = ('no pad 1', ('',))
        f = lambda v: 0.0 if abs(v) < .005 else v
        R['Center'] = ('in the middle of the pads' if not f(ax-mx) and not f(ay-my) else 'off the middle by %.2f, %.2f' % (f(ax-mx), f(ay-my)), (ax-mx, ay-my))
    return R
def silk_match(A, B, near=.25):
    """which silkscreen is in both parts (within near mm), only in A, only in B: three lists of pieces ((x, y), (x, y), layer)"""
    def pieces(P):
        r = []
        for L, l, _ in P['lines']:
            if L not in (SILK, BSILK): continue
            for (x0, y0), (x1, y1) in zip(l, l[1:]):
                n = max(1, int(math.hypot(x1-x0, y1-y0)/.12)); q = [(x0+(x1-x0)*i/n, y0+(y1-y0)*i/n) for i in range(n+1)]; r += [(u, v, L) for u, v in zip(q, q[1:])]
        return r
    def split(p, q):
        grid = {}
        for u, v, L in q: x, y = (u[0]+v[0])/2, (u[1]+v[1])/2; grid.setdefault((L, int(x//.5), int(y//.5)), []).append((x, y))
        yes, no = [], []
        for u, v, L in p:
            x, y = (u[0]+v[0])/2, (u[1]+v[1])/2; i, j = int(x//.5), int(y//.5)
            hit = any((x-a)**2+(y-b)**2 <= (near+.03)**2 for di in (-1, 0, 1) for dj in (-1, 0, 1) for a, b in grid.get((L, i+di, j+dj), ()))
            (yes if hit else no).append((u, v, L))
        return yes, no
    a, b = pieces(A), pieces(B); both, xa = split(a, b); _, xb = split(b, a); return both, xa, xb
def runs(p):
    """how many separate lines a list of pieces makes; leftovers too short to matter do not count"""
    ends, up = {}, list(range(len(p)))
    def top(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    for i, (u, v, L) in enumerate(p):
        for q in (u, v): up[top(i)] = top(ends.setdefault((L, round(q[0], 2), round(q[1], 2)), i))
    size = {}
    for i, (u, v, _) in enumerate(p): size[top(i)] = size.get(top(i), 0)+math.hypot(u[0]-v[0], u[1]-v[1])
    return sum(1 for v in size.values() if v > .2)
def differences(A, B, silk=None, strict=False):
    a, b = measures(A), measures(B); r = []
    for k in ('Pads', 'Pad size', 'Pitch', 'Rows apart', 'Outline', 'Drill', 'Pin 1', 'Center'):
        if k not in a and k not in b: continue
        x, y = a.get(k, ('none', ())), b.get(k, ('none', ())); same = len(x[1]) == len(y[1]) and all(u == v if isinstance(u, str) or isinstance(v, str) else abs(u-v) < .0151 for u, v in zip(x[1], y[1]))
        r.append((k, x[0], y[0], same))
    if silk:                                                # two different parts never have the same silkscreen, so it only counts against the KiCad original
        a, b = runs(silk[1]), runs(silk[2]); t = lambda n, w: '%d line%s %s' % (n, '' if n == 1 else 's', w)
        if strict: r.append(('Silkscreen', 'as KiCad has it', ', '.join(x for x in (b and t(b, 'added'), a and t(a, 'missing')) if x) or 'same', not a and not b))
        elif a or b: r.append(('Silkscreen', t(a, 'only here') if a else 'all in both', t(b, 'only here') if b else 'all in both', None))
        else: r.append(('Silkscreen', 'same', 'same', None))
    return r

def window(lib=None, version=None, outdir=None, listfile=None, libfile=None):
    import threading, queue, tkinter as tk
    from tkinter import ttk, filedialog, messagebox, simpledialog, font as tkfont
    try:
        import ctypes; ctypes.windll.shcore.SetProcessDpiAwareness(1)      # sharp text on Windows
    except Exception: pass
    root = tk.Tk(); root.title('KIC2ORC %s' % VERSION); jobs = queue.Queue()
    big = root.winfo_fpixels('1i')/96; folders = Folders(outdir)
    try:                                                    # Windows says how much room there is beside the taskbar, and how thick a window's frame is
        import ctypes; from ctypes import wintypes
        q = wintypes.RECT(); m = ctypes.windll.user32.GetSystemMetrics
        if not ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(q), 0): raise OSError
        ax, ay, aw, ah = q.left, q.top, q.right-q.left, q.bottom-q.top; fx = 2*(m(32)+m(92)); fy = fx+m(4)
    except Exception: ax, ay, aw, ah, fx, fy = 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()-60, 10, 40
    W0, H0 = int(min(1280*big, aw-fx)), int(min(760*big, ah-fy)); root.geometry('%dx%d+%d+%d' % (W0, H0, ax+(aw-W0-fx)//2, ay+(ah-H0-fy)//2))
    root.minsize(min(int(1160*big), aw-fx), min(int(520*big), ah-fy))
    st = ttk.Style(); st.configure('Treeview', rowheight=int(21*big))
    st.map('Treeview', foreground=[q for q in st.map('Treeview', query_opt='foreground') if q[:2] != ('!disabled', '!selected')])   # some Tk versions ignore row colors without this

    class W: pass
    w = W(); w.src = None; w.zip = lib; w.names = []; w.hits = []; w.orc = None; w.pins = []        # left: where parts come from
    w.lib = None; w.path = None; w.rows = []; w.saved = True; w.sort = None; w.few = None; w.at = {}; w.only = False       # right: the library being worked on
    w.side = None; w.id = None; w.text = None; w.pic = None; w.turn = 0; w.edit = None; w.seen = None; w.left = None; w.right = None   # middle: the part being looked at
    w.cmp = None; w.detail = False; w.last = None; w.wide = None; w.auto = None; w.mute = None; w.texts = {}; w.ticket = 0; w.scale = None; w.mid = None; w.busy = False; w.closed = False
    BG, SMT, THT, ONE, LEG, CYD, ORA, BLU = '#101418', '#c8453a', '#c9a227', '#3fbf5f', '#e8e8e8', '#6f7f8f', '#ff9a2e', '#4aa3ff'

    left = ttk.Frame(root, padding=6); mid = ttk.Frame(root, padding=6); right = ttk.Frame(root, padding=6); foot = ttk.Frame(root, padding=(8, 2))
    foot.pack(side='bottom', fill='x'); left.pack(side='left', fill='y'); right.pack(side='right', fill='y'); mid.pack(side='left', fill='both', expand=True)
    status = tk.StringVar(value='Connecting...'); ttk.Label(foot, textvariable=status).pack(side='left')
    half = dict(side='left', fill='x', expand=True)
    def buttons_row(parent, *texts, gap=2):
        f = ttk.Frame(parent); f.pack(side='bottom', fill='x', pady=(gap, 0)); r = [ttk.Button(f, text=t, width=15) for t in texts]
        for b in r: b.pack(**half)
        return r
    def table(parent, cols, mode):
        f = ttk.Frame(parent); t = ttk.Treeview(f, columns=[c for c, _ in cols], show='headings', height=6, selectmode=mode)
        for c, n in cols: t.heading(c, text=c, anchor='w'); t.column(c, width=int(n*big), anchor='w')
        b = ttk.Scrollbar(f, command=t.yview); t.configure(yscrollcommand=b.set); b.pack(side='right', fill='y'); t.pack(side='left', fill='both', expand=True); return f, t

    # left: the source, always read-only
    ttk.Label(left, text='Parts from (read only):').pack(anchor='w'); q = ttk.Frame(left); q.pack(fill='x', pady=(2, 6))
    b_net = ttk.Button(q, text='KiCad online', width=12); b_zip = ttk.Button(q, text='KiCad zip...', width=12); b_orc = ttk.Button(q, text='OrCAD parts...', width=15)
    for b in (b_net, b_zip, b_orc): b.pack(**half)
    hint = tk.StringVar(); ttk.Label(left, textvariable=hint).pack(anchor='w')
    def search_box(parent, var, pad):
        f = ttk.Frame(parent); f.pack(fill='x', pady=pad); x = tk.Label(f, text='', width=2, font=('TkDefaultFont', 10, 'bold'), fg='#c00000', cursor='hand2'); x.pack(side='left'); e = ttk.Entry(f, textvariable=var); e.pack(side='left', fill='x', expand=True)
        def wipe(*_): var.set(''); e.focus_set()
        x.bind('<Button-1>', wipe); e.bind('<Escape>', wipe); var.trace_add('write', lambda *_: x.configure(text='\u2715' if var.get() else '')); return e, x
    seek = tk.StringVar(); box, x_left = search_box(left, seek, (2, 4))
    count = tk.StringVar(); ttk.Label(left, textvariable=count).pack(side='bottom', anchor='w')
    f, hits = table(left, (('KiCad part', 260), ('Folder', 110)), 'browse'); f.pack(fill='both', expand=True)

    # middle: the picture. The bottom rows are packed first so a small window shrinks the picture, never the buttons
    title = tk.StringVar(value='Pick a part to see it'); ttk.Label(mid, textvariable=title, font=('TkDefaultFont', 11, 'bold')).pack(anchor='w')
    info = tk.StringVar(); li = ttk.Label(mid, textvariable=info, justify='left'); li.pack(anchor='w', fill='x')
    name, note, tl = tk.StringVar(), tk.StringVar(), tk.StringVar(value='Turn: 0')
    act = ttk.Frame(mid); act.pack(side='bottom', fill='x', pady=(4, 0)); bar = ttk.Frame(mid); bar.pack(side='bottom', fill='x', pady=(4, 0))
    tip = tk.StringVar(); tr = ttk.Frame(mid); tr.pack(side='bottom', fill='x'); b_cmp = ttk.Button(tr, text='Compare', width=17); b_cmp.pack(side='right'); b_det = ttk.Button(tr, text='Detail', width=7); hot = dict(bg=ORA, fg='#1a1000', activebackground='#ffb45e', relief='raised', bd=1, font=('TkDefaultFont', 9, 'bold')); b_t2 = tk.Button(tr, text='Turn 90', **hot); b_stop = tk.Button(tr, text='Stop comparing', **hot); ttk.Label(tr, textvariable=tip).pack(side='left')
    numbers = tk.Frame(mid, bg=BG); cv = tk.Canvas(mid, bg=BG, highlightthickness=0, width=300, height=200); cv.pack(fill='both', expand=True, pady=4)
    ttk.Label(bar, text='Name').pack(side='left'); en = ttk.Entry(bar, textvariable=name, width=14); en.pack(side='left', padx=(3, 8))
    ttk.Label(bar, text='Note').pack(side='left'); eo = ttk.Entry(bar, textvariable=note, width=10); eo.pack(side='left', padx=(3, 0), fill='x', expand=True)
    b_turn = ttk.Button(act, text='Turn 90', width=8); b_turn.pack(side='left'); ttk.Label(act, textvariable=tl, width=9).pack(side='left', padx=(4, 4))
    b_add = ttk.Button(act, text='Add >>', width=14); b_add.pack(side='right'); b_fp = ttk.Button(act, text='Save .FP...', width=10); b_fp.pack(side='right', padx=4)

    # right: the library being worked on
    have = tk.StringVar(); q = ttk.Frame(right); q.pack(fill='x'); ver = ttk.Label(q, text='Version %s' % VERSION, foreground='#2f6fb0', cursor='hand2'); ver.pack(side='right')
    ver.bind('<Button-1>', lambda e: messagebox.showinfo('KIC2ORC version history', history(), parent=root)); ttk.Label(right, textvariable=have).pack(anchor='w')
    pick = tk.StringVar(); _, x_right = search_box(right, pick, (2, 0))
    b_up, = buttons_row(right, 'Update from KiCad', gap=8)
    b_open, b_list = buttons_row(right, 'Add a list...', 'Save list...')
    b_mlb, b_lib = buttons_row(right, 'Open library...', 'Save library...', gap=8)
    b_only, b_clear = buttons_row(right, 'Show changes', 'Clear')
    b_rev, b_one = buttons_row(right, 'Revert to KiCad', 'Save .FP...')
    b_del, b_dup = buttons_row(right, 'Delete', 'Duplicate...')
    COLS = ('Name', 'KiCad part', 'Turn')
    f, lib_t = table(right, ((COLS[0], 90), (COLS[1], 190), (COLS[2], 44)), 'extended'); f.pack(fill='both', expand=True, pady=(4, 2))
    gone = tkfont.nametofont('TkDefaultFont').copy(); gone.configure(overstrike=True); w.fonts = gone
    lib_t.tag_configure('special', foreground='#c00000'); lib_t.tag_configure('new', foreground='#1450c8'); lib_t.tag_configure('gone', foreground='#808080', font=gone)

    # shown over the middle of the window while something slow is going on; it says what the bottom line says
    wbox = tk.Frame(root, bg='#ffffff', highlightthickness=2, highlightbackground='#2f6fb0', padx=int(24*big), pady=int(16*big)); w.slow = 0; w.boxed = None
    tk.Label(wbox, text='Working...', bg='#ffffff', fg='#000000', font=('TkDefaultFont', 13, 'bold')).pack()
    tk.Label(wbox, textvariable=status, bg='#ffffff', fg='#000000', wraplength=int(380*big), justify='center').pack(pady=(6, 10))
    wbar = ttk.Progressbar(wbox, mode='indeterminate', length=int(380*big)); wbar.pack()
    def box_on():
        w.boxed = None
        if w.slow: wbox.place(relx=.5, rely=.45, anchor='center'); wbox.lift(); wbar.start(30)
    def box_off():
        if w.slow: return
        if w.boxed: root.after_cancel(w.boxed); w.boxed = None
        wbar.stop(); wbox.place_forget()

    # slow work goes to a thread; its answer comes back here
    def work(fn, done, *a):
        w.slow += 1
        if not w.boxed and not wbox.winfo_ismapped(): w.boxed = root.after(350, box_on)
        def go():
            try: r = (done, fn(*a), None)
            except (Refuse, Stop) as e: r = (done, None, str(e))
            except Exception as e: r = (done, None, '%s: %s' % (type(e).__name__, e))
            jobs.put(r)
        threading.Thread(target=go, daemon=True).start()
    def poll():
        while True:
            try: done, r, err = jobs.get_nowait()
            except queue.Empty: break
            w.slow -= 1; box_off()
            try: done(r, err)
            except Exception as e:                          # one bad answer must not stop the ones after it
                if w.closed: return
                w.busy = False; buttons(); trouble(e)
        if not w.closed: root.after(60, poll)
    def trouble(e): oops('Something went wrong that should not have: %s: %s\nNo file was changed by it. Please report this.' % (type(e).__name__, e))
    root.report_callback_exception = lambda t, e, tb: None if w.closed else trouble(e)
    def oops(err): status.set(err.split('\n')[0]); messagebox.showerror('KIC2ORC', err, parent=root)

    # where the KiCad parts come from: the site, or a downloaded zip
    def connect(v, zip_=None, then=None, stay=False, fail=None):
        w.busy = True; buttons(); status.set('Opening the zip...' if zip_ else 'Connecting...'); at = [None]
        def go(): s = at[0] = Local(zip_) if zip_ else GitLab(v); n = sorted(s.index()); return s, n
        def tick():
            if not w.busy or w.closed or zip_: return
            n = len(at[0].names or []) if at[0] else 0
            if n: status.set('Getting the list of KiCad part names, first time only: %d so far...' % n)
            root.after(250, tick)
        def done(r, err):
            w.busy = False
            if not err and not r[1]: err = 'There are no KiCad parts in ' + os.path.basename(zip_ or '')
            if err: buttons(); oops(err); return fail and fail()
            w.src, w.names = r; w.zip = zip_; w.texts.clear()
            if not stay: w.orc = None
            root.title('KIC2ORC %s  -  %s' % (VERSION, w.src.title())); status.set('%d KiCad parts to choose from.' % len(w.names))
            if not w.orc: left_heads(); seek.set(''); search()
            buttons()
            if then: then()
        if not zip_: status.set('Connecting. The first time, reading the list of part names takes a little while...')
        tick(); work(go, done)
    def left_heads():
        o = w.orc; hint.set('Parts in %s' % os.path.basename(w.orc_path) if o else 'Find a KiCad part (for example: soic-8, or header 2x05)')
        hits.heading('#1', text='OrCAD part' if o else 'KiCad part'); hits.heading('#2', text='Pads' if o else 'Folder'); hits.configure(selectmode='extended' if o else 'browse')
    def drop_left(): w.left = None
    def search(*_):
        hits.delete(*hits.get_children()); drop_left(); q = seek.get().split()
        if w.orc:
            q = [y.lower() for x in q for y in x.split('*') if y]
            w.hits = [i for i, x in enumerate(w.orc) if all(y in ('%s %s' % (x.name, x.kid or x.note)).lower() for y in q)]
            for i in w.hits: hits.insert('', 'end', iid=str(i), values=(w.orc[i].name, w.pins[i]), tags=() if w.orc[i].kid else ('special',))
            count.set('%d of %d parts. Shift and Ctrl pick several' % (len(w.hits), len(w.orc))); buttons(); return
        w.hits = find(w.names, q)
        for i, p in enumerate(w.hits): hits.insert('', 'end', iid=str(i), values=(base(p), folder(p)))
        count.set('' if not w.names else 'Nothing matches' if not w.hits else 'All %d parts, by folder. Type to narrow it down' % len(w.hits) if len(w.hits) == len(w.names) else '%d match%s' % (len(w.hits), '' if len(w.hits) == 1 else 'es')); buttons()
    hits.tag_configure('special', foreground='#c00000')
    wait = [None]
    def typed(*_):
        if wait[0]: root.after_cancel(wait[0])
        wait[0] = root.after(180, search)
    seek.trace_add('write', typed)

    # the picture
    def label(kid): return kid.split(':', 1)[1]
    def look(P, ttl, facts_=None):
        """put a part in the middle"""
        w.pic = P
        if w.cmp: tl.set('Turn: %d' % w.turn); return recompare()
        details(); w.scale = None; title.set(ttl); info.set(facts(P) if P else facts_ or ''); tl.set('Turn: %d' % w.turn); side_note(); draw(); buttons()
    def empty(): w.side = w.edit = w.id = w.text = None; w.turn = 0; name.set(''); note.set(''); look(None, 'Pick a part to see it')
    def kicad(text, turn, kid, nt, ver, ttl):
        """a KiCad part the way it will be saved"""
        try: return picture(text, turn, kid, nt, ver), None
        except Refuse as e: return None, 'Cannot be converted for PCB386+: %s' % e
        except Exception as e: return None, 'Cannot be read: %s' % e
    def as_is(file, i, deg=0):
        """a part exactly as it is in an OrCAD library"""
        try: return spun(file.part(i), deg), None
        except Exception as e: return None, 'Cannot be read: %s' % e
    def side_note(): tip.set('White = overlap' if w.cmp else 'Green = pad 1.  Wheel zooms, drag moves.')
    def steady(f):
        """the zoom for the next part: f fits it. Out for a bigger one, but not back in for a smaller one until it would be over twice the size"""
        w.last = w.last if w.last and w.last <= f <= 2*w.last else f; return w.last
    def frame(W_, H_, *parts):
        """center on the body, or on the two together, and size to it"""
        if w.scale is None: a, b, c, d = body_box(*parts); w.scale = steady(min((W_-50)/max(c-a, .1), (H_-50)/max(d-b, .1))); w.mid = ((a+c)/2, (b+d)/2)
    def draw_two():
        """two parts over each other, one color each; white where their pads overlap"""
        cv.delete('all'); A, B, W_, H_ = w.cmp['A'], w.cmp['b'], cv.winfo_width(), cv.winfo_height()
        if W_ < 20: return
        S = [(ORA, '#7a3d00', [(p, [corners(b) for b in p[3]]) for p in A['pads'] if p[3]], A), (BLU, '#003a75', [(p, [corners(b) for b in p[3]]) for p in B['pads'] if p[3]], B)]
        frame(W_, H_, A, B)
        k = w.scale; X = lambda x: W_/2+(x-w.mid[0])*k; Y = lambda y: H_/2+(y-w.mid[1])*k; flat = lambda c: [v for x, y in c for v in (X(x), Y(y))]
        for col, _, ps, _ in S:
            for _, cs in ps:
                for c in cs: cv.create_polygon(*flat(c), fill=col, outline='')
        side = lambda c: (min(x for x, _ in c), min(y for _, y in c), max(x for x, _ in c), max(y for _, y in c)); bs = [(c, side(c)) for _, cs in S[1][2] for c in cs]
        for _, cs in S[0][2]:
            for c in cs:
                m = side(c)
                for d, n in bs:
                    if m[0] < n[2] and m[2] > n[0] and m[1] < n[3] and m[3] > n[1]:
                        t = common(c, d)
                        if t: cv.create_polygon(*flat(t), fill='#ffffff', outline='')
        for col, _, _, P in S:
            for L, l, wd in P['lines']:
                if len(l) > 1 and L not in (SILK, BSILK): cv.create_line(*flat(l), fill=col, width=2 if L == ASSY else 1, **({} if L in (ASSY, FCU, BCU, ALLCU) else {'dash': (4, 3)}))
            for x, y, d in P['holes'] + [(p[1], p[2], p[4]) for p in P['pads'] if p[4]]: cv.create_oval(X(x-d/2), Y(y-d/2), X(x+d/2), Y(y+d/2), outline=col, width=2)
        for p, col, wd in zip(w.cmp['silk'], ('#ffffff', ORA, BLU), (1, 5, 5)):       # in both: thin and white; only in one: thick, in its color
            for u, v, _ in p: cv.create_line(*flat((u, v)), fill=col, width=wd, capstyle='round')
        for e, (_, dark, ps, _) in zip((-1, 1), S):                  # orange's numbers up or left, blue's down or right
            for p, cs in ps:
                b = side(cs[0]); u, v = (b[2]-b[0])*k, (b[3]-b[1])*k; tall = v >= u; z = int(min((v*.42 if tall else v*.7), (u*.8 if tall else u*.42)/max(len(p[0])*.62, 1), 20*big))
                if p[0] and z >= 7: cv.create_text(X((b[0]+b[2])/2)+(0 if tall else e*u/4), Y((b[1]+b[3])/2)+(e*v/4 if tall else 0), text=p[0], fill=dark, font=('TkDefaultFont', -z, 'bold'))
        for P, col, z in ((A, ORA, 9), (B, BLU, 5)):
            a, b = X(P['at'][0]), Y(P['at'][1])
            for q in ((a-z, b, a+z, b), (a, b-z, a, b+z)): cv.create_line(*q, fill=col, width=2)
        cv.create_rectangle(2, 2, W_-3, H_-3, outline=ORA, width=5)
        if w.cmp['kind'] == 'kicad': arrow(W_-52*big, 1, ORA); arrow(W_-34*big, -1, BLU)       # both come from the right: facing each other
        else: arrow(24*big, -1, ORA); arrow(W_-24*big, 1, BLU)
    def arrow(x, way, col):
        """a head at the top of the picture, pointing left (-1) or right (1)"""
        y, a, b = 24*big, 9*big*way, 11*big; cv.create_polygon(x+a, y, x-a, y-b, x-a, y+b, fill=col, outline=BG)
    def draw(*_):
        if w.cmp: return draw_two()
        cv.delete('all'); P = w.pic; W_, H_ = cv.winfo_width(), cv.winfo_height()
        if not P or W_ < 20: return
        frame(W_, H_, P)
        k = w.scale; X = lambda x: W_/2+(x-w.mid[0])*k; Y = lambda y: H_/2+(y-w.mid[1])*k
        def shape(x0, y0, x1, y1, oval, col, tilt=0):
            a, b, c, d = X(x0), Y(y0), X(x1), Y(y1); r = min(c-a, d-b)
            if tilt:
                m, n, u, v = (a+c)/2, (b+d)/2, (c-a)/2, (d-b)/2; z = max(u, v)-r/2; e = [(-z, 0), (z, 0)] if u > v else [(0, -z), (0, z)]
                q = [tuple(i+j for i, j in zip((m, n), rot(*p, tilt))) for p in (e if oval else [(-u, -v), (u, -v), (u, v), (-u, v)])]; f = [i for p in q for i in p]
                if oval: cv.create_line(*f, width=r, capstyle='round', fill=col)
                else: cv.create_polygon(*f, fill=col, outline='')
                return
            if not oval: cv.create_rectangle(a, b, c, d, fill=col, outline='')
            elif abs((c-a)-(d-b)) < 1: cv.create_oval(a, b, c, d, fill=col, outline='')
            elif c-a > d-b: cv.create_line(a+r/2, (b+d)/2, c-r/2, (b+d)/2, width=r, capstyle='round', fill=col)
            else: cv.create_line((a+c)/2, b+r/2, (a+c)/2, d-r/2, width=r, capstyle='round', fill=col)
        def path(l, col, wd=1, **o): cv.create_line(*[v for q in l for v in (X(q[0]), Y(q[1]))], fill=col, width=max(1, wd), **o)
        UND, top = '#3a6ea5', {SILK: LEG, BSILK: '#a58be0', ASSY: '#ffd84d'}
        for L, l, wd in P['lines']:
            if L == BCU: path(l, UND, wd*k, capstyle='round')
        for L, l, wd in P['lines']:
            if L in (FCU, ALLCU): path(l, SMT, wd*k, capstyle='round')
            elif L not in top and L != BCU: path(l, CYD, dash=(4, 3))
        for n, x, y, B, dr, under, win in sorted(P['pads'], key=lambda p: not p[5]):
            for b in B: shape(*b[:4], b[4] == OVAL, ONE if n == '1' else UND if under else THT if dr or b[5] == ALLCU else SMT, b[6] if len(b) > 6 else 0)
            for b in win: cv.create_rectangle(X(b[0]), Y(b[1]), X(b[2]), Y(b[3]), outline='#ffc9c2', dash=(3, 2))
            if dr: shape(x-dr/2, y-dr/2, x+dr/2, y+dr/2, True, BG)
        for x, y, d in P['holes']: cv.create_oval(X(x-d/2), Y(y-d/2), X(x+d/2), Y(y+d/2), outline='#9aa7b4', dash=(2, 2))
        for l in P['keep']: path(l, '#e05fd0', 2, dash=(6, 4))
        for L, l, wd in P['lines']:
            if L in top: path(l, top[L], 2 if L == ASSY else wd*k, capstyle='round')
        for L, t, x, y, h, an in P['words']:
            z = int(h*k*1.15)
            if z >= 5: cv.create_text(X(x), Y(y), text=t, fill=top.get(L, SMT if L == FCU else UND if L == BCU else CYD), font=('TkFixedFont', -min(z, 300)), angle=an)
        for n, x, y, B, dr, _, _ in P['pads']:
            if not B: continue
            b = B[0]; z = int(min((b[3]-b[1])*k*.75, (b[2]-b[0])*k*1.2/max(len(n), 1), 22*big))
            if n and z >= 7: cv.create_text(X((b[0]+b[2])/2), Y((b[1]+b[3])/2), text=n, fill='white', font=('TkDefaultFont', -z))
        a, b = X(P['at'][0]), Y(P['at'][1])
        for q in ((a-7, b, a+7, b), (a, b-7, a, b+7)): cv.create_line(*q, fill='#39c5ff')
        if w.side: arrow(20*big if w.side == 'left' else W_-20*big, -1 if w.side == 'left' else 1, '#ffffff')
    def zoom(e, up):
        if not w.scale: return
        k = 1.25 if up else .8; dx, dy = (e.x-cv.winfo_width()/2)/w.scale, (e.y-cv.winfo_height()/2)/w.scale
        w.mid = (w.mid[0]+dx*(1-1/k), w.mid[1]+dy*(1-1/k)); w.scale *= k; w.last = w.scale; draw()
    grab = [0, 0]
    def press(e): grab[:] = [e.x, e.y]
    def drag(e):
        if w.scale: w.mid = (w.mid[0]-(e.x-grab[0])/w.scale, w.mid[1]-(e.y-grab[1])/w.scale); grab[:] = [e.x, e.y]; draw()
    def fit(*_): w.scale = w.last = None; draw()
    def resized(e):
        li.configure(wraplength=max(200, e.width-4)); w.scale = None
        if w.wide != (root.winfo_width(), root.winfo_height()): w.wide = (root.winfo_width(), root.winfo_height()); w.last = None      # the window itself changed; otherwise a line of text above did
        draw()
    cv.bind('<Configure>', resized); cv.bind('<MouseWheel>', lambda e: zoom(e, e.delta > 0)); cv.bind('<Button-4>', lambda e: zoom(e, True)); cv.bind('<Button-5>', lambda e: zoom(e, False))
    cv.bind('<Button-1>', press); cv.bind('<B1-Motion>', drag); cv.bind('<Double-Button-1>', fit)

    # comparing: the last part picked on the left in orange, over the one picked on the right in blue
    def pair():
        """what Compare would show now: (name, picture maker) twice"""
        r = w.right if w.right in w.rows else None
        if w.side == 'right' and r and not r.kid and r.hint: return 'kicad', r
        if w.left and r: return 'left', r
        return None
    def right_pic(r):
        if r.copy or r.old is not None and r.state in ('', 'DELETE'): f, i = r.copy or (w.lib, r.old); return as_is(f, i)
        return kicad(r.text, r.turn, r.kid, r.note, r.ver, '')
    def compare():
        if w.cmp: return again()
        p = pair()
        if not p: return
        r = p[1]; B, err = right_pic(r)
        if not B: return oops(err)
        def show(A, an):
            w.cmp = dict(kind=p[0], a=A, an=an, b=B, bn=r.name, row=r, turn=0); w.scale = None; compared()
        if p[0] == 'left': show(w.left[1], w.left[0])
        else:
            kid, turn, ver, nt = r.hint
            def done(t, err):
                if err or not t: return oops(err or 'KiCad does not have ' + kid)
                A, e = kicad(t, turn, kid, nt, ver, '')
                if not A: return oops(e)
                show(A, 'KiCad original')
            need(kid, done)
    def recompare():
        """another part was picked while comparing: it takes the place of the one on its side. With nothing to go on, the last pair stays"""
        c = w.cmp; r = w.right if w.right in w.rows else None; L = w.left; buttons()
        def go(A, an, B, r):
            if w.cmp is not c: return
            if A is not c['a']: c['turn'] = 0
            c.update(a=A, an=an, b=B, bn=r.name if r else c['bn'], row=r or c['row']); w.scale = None; compared()
        if w.side == 'left' and L:
            c['kind'] = 'left'; go(L[1], L[0], c['b'], None)
        elif w.side == 'right' and r:
            B, err = right_pic(r)
            if not B: return
            if c['kind'] == 'left': return go(c['a'], c['an'], B, r)
            if r.kid or not r.hint: return                       # nothing to compare it with; the last pair stays
            kid, turn, ver, nt = r.hint
            def done(t, err):
                A = t and kicad(t, turn, kid, nt, ver, '')[0]
                if A: go(A, 'KiCad original', B, r)
            need(kid, done)
    def compared():
        c = w.cmp; A = spun(c['a'], c['turn']); c['A'] = shifted(A, c['b']['at'][0]-A['at'][0], c['b']['at'][1]-A['at'][1]); c['silk'] = silk_match(c['A'], c['b']); c['rows'] = differences(c['A'], c['b'], c['silk'], c['kind'] == 'kicad')
        title.set('%s (orange)   over   %s (blue)' % (c['an'], c['bn'])); z = [x[0].lower() + (', ' + x[2] if x[0] == 'Silkscreen' else '') for x in c['rows'] if x[3] is False]
        info.set('Different: ' + ', '.join(z) if z else 'No difference in pads, outline, drills, pin 1 or center' + (', or silkscreen' if c['kind'] == 'kicad' else '')); b_t2.configure(text='Turn 90' + (' (%d)' % c['turn'] if c['turn'] else '')); side_note(); details(); draw(); buttons()
    def details(flip=False):
        if flip: w.detail = not w.detail
        for x in numbers.winfo_children(): x.destroy()
        if not w.cmp or not w.detail: numbers.pack_forget(); return
        c = w.cmp; rows = [('mm', c['an'], c['bn'], None)] + c['rows']
        for i, (k, a, b, same) in enumerate(rows):
            col = '#ff6b5e' if same is False else '#d8dee4'
            for j, t in enumerate((k, a, b)): tk.Label(numbers, text=t, bg=BG, fg=(ORA if j == 1 else BLU if j == 2 else '#d8dee4') if i == 0 else col, anchor='w', justify='left', wraplength=int(210*big), padx=8).grid(row=i, column=j, sticky='w')
        numbers.pack(before=cv, fill='x', pady=(4, 0))
    def again():
        """back from a comparison to the part that was there"""
        w.cmp = None; details()
        if w.side == 'right' and w.edit: chosen(force=True)
        elif w.side == 'left' and w.left: look(w.left[1], w.left[0])
        else: empty()

    # which buttons make sense now, and what they say
    def tidy(): return re.sub(r'[^!-~]|[|#]', '', name.get().upper())
    def picked_rows(): return [w.at[i] for i in lib_t.selection() if i in w.at]
    def changed(): return w.edit is not None and w.edit.kid and w.edit.state != 'DELETE' and (tidy(), w.id, w.turn, clean(note.get())) != w.edit.key()
    def buttons():
        on = lambda b, x: b.state(['!disabled' if x else 'disabled']); idle = not w.busy; sel = picked_rows(); one = sel[0] if len(sel) == 1 else None; L = w.side == 'left'; many = L and w.orc and len(hits.selection()) > 1
        plain = bool(w.pic) and not w.cmp; edit = plain and (L and not w.orc or w.side == 'right' and w.edit is not None and bool(w.edit.kid) and w.edit.state != 'DELETE')
        b_add.configure(text='Add %d >>' % len(hits.selection()) if many else 'Add >>' if w.side != 'right' else 'Apply changes')
        on(b_add, idle and not w.cmp and (many or L and w.pic or w.side == 'right' and plain and changed()))
        on(b_fp, idle and plain and w.side); on(b_turn, plain)
        for b in (en, eo): on(b, edit)
        b_cmp.configure(text='Compare to KiCad' if (pair() or ' ')[0] == 'kicad' else 'Compare'); on(b_cmp, idle and pair())
        if w.cmp and not b_stop.winfo_manager(): b_cmp.pack_forget(); b_stop.pack(side='right'); b_t2.pack(side='right', padx=4); b_det.pack(side='right')
        elif not w.cmp and b_stop.winfo_manager(): [b.pack_forget() for b in (b_stop, b_t2, b_det)]; b_cmp.pack(side='right')
        dead = bool(sel) and all(r.state == 'DELETE' for r in sel); undo = one and one.state in ('CHANGED', 'REVERT')
        b_del.configure(text='Undelete' if dead else 'Undo' if undo else 'Delete' if len(sel) < 2 else 'Delete %d' % len(sel)); on(b_del, sel and idle)
        on(b_dup, one and one.state != 'DELETE' and idle); on(b_one, one and idle); on(b_rev, one and not one.kid and one.hint and one.state != 'DELETE' and idle and w.src)
        k = sum(1 for r in w.rows if r.kid); n = sum(1 for r in w.rows if r.state); on(b_lib, w.rows and idle and (n or w.lib)); on(b_list, k and idle); on(b_up, w.lib and k and idle and w.src)
        b_only.configure(text='Show all' if w.only else 'Show changes (%d)' % n if n else 'Show changes'); on(b_only, n or w.only); on(b_clear, idle and (w.rows or w.lib or pick.get()))
        for b in (b_mlb, b_open, b_zip, b_net, b_orc): on(b, idle)
        for b, t, x in ((b_net, 'KiCad online', not w.orc and not w.zip), (b_zip, 'KiCad zip...', not w.orc and w.zip), (b_orc, 'OrCAD parts...', w.orc)): b.configure(text=('\u25cf ' if x else '') + t)
        a, b = sum(1 for r in w.rows if not r.kid and r.note != EDITED), sum(1 for r in w.rows if not r.kid and r.note == EDITED)
        have.set('%s: %s%s%s' % (os.path.basename(w.path) if w.lib else 'New library', 'no parts yet' if not w.rows else '%d part%s' % (len(w.rows), '' if len(w.rows) == 1 else 's'), (', %d your own' % a if a else '') + (', %d edited' % b if b else ''), ', %d shown' % w.few if w.few is not None else ''))

    # the right-hand list, as it is looked at: filtered and sorted. The library keeps its own order
    def shown(r): return r.name, (r.state + '   ' if r.state else '') + r.what(), (r.turn or '') if r.kid else ''
    def fill(sel=None):
        """sel: rows to have picked afterward"""
        sel = [r for r in (picked_rows() if sel is None else sel) if r in w.rows]
        if w.only and not any(r.state for r in w.rows): w.only = False
        q = [y for x in pick.get().lower().split() for y in x.split('*') if y]
        v = [r for r in w.rows if (r.state or not w.only) and all(x in ('%s %s %s %s' % (r.name, r.kid or '', r.note, r.state)).lower() for x in q)]
        if w.sort:
            c, down = w.sort; v.sort(key=lambda r: [(0, int(x), '') if x.isdigit() else (1, 0, x) for x in re.split(r'(\d+)', str(shown(r)[c] or 0).lower()) if x], reverse=down)
        lib_t.delete(*lib_t.get_children()); w.at = {str(i): r for i, r in enumerate(v)}; w.few = len(v) if q or w.only else None
        for i, r in enumerate(v): lib_t.insert('', 'end', iid=str(i), values=shown(r), tags=('gone',) if r.state == 'DELETE' else ('new',) if r.state else () if r.kid else ('special',))
        for c, t in enumerate(COLS): lib_t.heading('#%d' % (c+1), text=t + (('  \u25bc' if w.sort[1] else '  \u25b2') if w.sort and w.sort[0] == c else ''))
        k = [str(i) for i, r in enumerate(v) if r in sel]
        if w.side != 'right': w.mute = tuple(k)                   # picking it here must not take the middle away from the left side
        if k: lib_t.selection_set(k); lib_t.see(k[-1])
        if w.side == 'right' and w.edit not in v: empty()
        buttons()
    def reveal(rows):
        """after adding: make sure the new ones can be seen"""
        fill(rows)
        if any(r not in w.at.values() for r in rows): pick.set(''); w.only = False; fill(rows)
    def order(c):
        w.sort = (c, False) if not w.sort or w.sort[0] != c else (c, True) if not w.sort[1] else None; fill()
    for c in range(3): lib_t.heading('#%d' % (c+1), command=lambda c=c: order(c))
    def only(): w.only = not w.only; fill()
    later = [None]
    def narrowed(*_):
        if later[0]: root.after_cancel(later[0])
        later[0] = root.after(180, fill)
    pick.trace_add('write', narrowed)
    soon = [None]
    def typing(*_):
        """the name or the note is being changed: the picture shows the note and the key that go with it"""
        buttons()
        if soon[0]: root.after_cancel(soon[0])
        def go():
            if w.pic and w.text and not w.cmp and w.id:
                P, _ = kicad(w.text, w.turn, w.id, note.get(), ver_now(), '')
                if P: w.pic = P; draw()
        soon[0] = root.after(300, go)
    note.trace_add('write', typing); name.trace_add('write', lambda *_: buttons())
    def ver_now(): return w.edit.ver if w.side == 'right' and w.edit and w.edit.text else w.src.version if w.src else ''

    # picking on the left
    def need(kid, done):
        """the KiCad text of one part, from memory or from the source"""
        if kid in w.texts: return done(w.texts[kid], None)
        if not w.src: return done(None, 'Still connecting, try again in a moment.' if w.busy else 'Not connected. Click KiCad online to try again.')
        t = w.ticket = w.ticket+1; status.set('Getting %s...' % label(kid))
        def back(got, err):
            if t != w.ticket: return                              # another part was picked meanwhile
            g = (got or {}).get(ids(kid)); status.set('')
            if g: w.texts[kid] = g[1]
            done(g and g[1], err)
        work(w.src.fetch, back, [ids(kid)])
    def picked(*_, force=False):
        s = hits.selection()
        if not s: return
        w.side, w.edit = 'left', None; w.ticket += 1
        if w.orc:
            i = int(s[-1]); x = w.orc[i]; w.id = w.text = None; w.turn = 0; name.set(x.name); note.set(x.note if x.kid else '')
            if len(s) > 1: w.left = None; return look(None, '%d parts picked' % len(s), 'Add puts them all in the library on the right.')
            P, err = as_is(*x.copy); w.left = (x.name, P) if P else None; return look(P, x.name + ('' if x.kid else '   (%s)' % x.note), err)
        p = w.hits[int(s[0])]; kid = folder(p)+':'+base(p); w.left = None
        def done(text, err):
            if w.side != 'left': return
            if not text: w.auto = None; w.id = w.text = None; return look(None, 'Could not get ' + base(p), (err or 'KiCad no longer has it').split('\n')[0])
            w.id, w.text, w.turn = kid, text, 0; name.set(suggest(base(p))); note.set(''); P, err = kicad(text, 0, kid, '', w.src.version, ''); w.left = (base(p), P) if P else None; look(P, base(p), err)
            if w.auto == kid: w.auto = None; P and add()
        need(kid, done)
    # picking on the right
    def chosen(*_, force=False):
        s = picked_rows()
        if not s or not force and w.mute == tuple(lib_t.selection()): return buttons()
        w.mute = None
        if len(s) > 1:
            w.side, w.edit, w.right = 'right', None, None; w.ticket += 1; w.id = w.text = None; return look(None, '%d parts picked' % len(s), 'Delete works on all of them.')
        r = s[0]
        if r is w.edit and w.side == 'right' and not force: return buttons()      # already showing, perhaps with changes not applied yet
        w.side, w.edit, w.right = 'right', r, r; w.ticket += 1; w.turn = r.turn if r.kid else 0; w.id = r.kid; w.text = None; name.set(r.name); note.set(r.note if r.kid else '')
        if not r.kid or r.state == 'DELETE': w.turn = 0; P, err = right_pic(r); return look(P, r.name + ('   (%s)' % r.note if not r.kid else '   (to be deleted)'), err)
        def done(text, err):
            if w.edit is not r or w.side != 'right': return
            if not text: w.id = None; P, e = right_pic(r); look(P, r.name); info.set((err or 'KiCad %s does not have %s' % (w.src.version, r.kid)).split('\n')[0]); return
            if r.text is None: r.ver = w.src.version if w.src else ''
            r.text = text; w.text = text; w.turn = r.turn; P, err = kicad(text, r.turn, r.kid, r.note, r.ver, ''); look(P, label(r.kid), err)
        done(r.text, None) if r.text else need(r.kid, done)
    def click(e, t, fn, side):
        """a click on a part that is already picked, while the middle shows the other side"""
        if t.identify_region(e.x, e.y) == 'cell' and w.side != side and len(t.selection()) == 1: fn(force=True)
    hits.bind('<<TreeviewSelect>>', picked); lib_t.bind('<<TreeviewSelect>>', chosen)
    hits.bind('<ButtonRelease-1>', lambda e: click(e, hits, picked, 'left')); lib_t.bind('<ButtonRelease-1>', lambda e: click(e, lib_t, chosen, 'right'))
    lib_t.bind('<Button-1>', lambda e: setattr(w, 'mute', None)); lib_t.bind('<Key>', lambda e: setattr(w, 'mute', None))
    for t in (hits, lib_t): t.bind('<Control-a>', lambda e, t=t: t.selection_set(t.get_children()) if t is lib_t or w.orc else None)

    # changing the list
    def touch(): w.saved = False
    def named(n): return next((r for r in w.rows if r.name == n), None)
    def fields():
        """the name and note as they can be stored"""
        n = tidy(); t = clean(note.get())
        if bad_name(n): messagebox.showinfo('KIC2ORC', 'Give the part a name first.' if not n else '%s...: %s.' % (n[:20], bad_name(n)), parent=root); en.focus_set(); return None
        name.set(n); note.set(t); return n, t
    def ask_name(ttl, text, start):
        while True:
            n = simpledialog.askstring(ttl, text, initialvalue=start, parent=root)
            if n is None: return None
            n = re.sub(r'[^!-~]|[|#]', '', n.upper())
            if not bad_name(n) and not named(n): return n
            text = 'That cannot be used: %s.' % bad_name(n) if bad_name(n) else '%s is already used in this library. Another name:' % n; start = n[:40]
    def turn():
        if w.cmp: w.cmp['turn'] = (w.cmp['turn']+90) % 360; return compared()
        w.turn = (w.turn+90) % 360
        if w.text and w.id: P, err = kicad(w.text, w.turn, w.id, note.get(), ver_now(), '')
        else:
            f, i = w.orc[int(hits.selection()[0])].copy if w.side == 'left' else w.edit.copy or (w.lib, w.edit.old); P, err = as_is(f, i, w.turn)
        if w.side == 'left' and w.left and P: w.left = (w.left[0], P)
        look(P, title.get(), err)
    def add(*_):
        if w.busy: return
        if w.cmp: status.set('Stop comparing first, then add it.'); return
        if w.side == 'right': return apply()
        if w.side != 'left' or not hits.selection(): return
        if w.orc: return add_copies([w.orc[int(i)] for i in hits.selection()])
        q = w.pic and w.id and fields()
        if not q: return
        d = named(q[0]); new = lambda n: Row(n, w.id, w.turn, q[1], state='NEW', text=w.text, ver=w.src.version)
        if d and (not d.kid or d.state == 'DELETE'):
            n = ask_name('Name taken', '%s is %s. Name for the new part:' % (d.name, 'waiting to be deleted' if d.state == 'DELETE' else d.note + ' here, and stays as it is'), q[0])
            if not n: return
            r = new(n); w.rows.append(r)
        elif d:
            if not messagebox.askyesno('KIC2ORC', '%s is already in the library (%s).\nReplace it?' % (q[0], label(d.kid)), parent=root): return
            r = d; r.change('CHANGED', q[0], w.id, w.turn, q[1], w.text, w.src.version)
        else: r = new(q[0]); w.rows.append(r)
        touch(); w.right = r; reveal([r]); status.set('%s is on the list. Save the library to keep it.' % r.name)
    def add_copies(xs):
        """parts out of the OrCAD library on the left, exactly as they are"""
        new = []
        for x in xs:
            n = x.name
            if named(n):
                n = ask_name('Name taken', '%s is already in the library on the right. Name for the one being added:' % n, n)
                if n is None:
                    if len(xs) == 1 or not messagebox.askyesno('KIC2ORC', 'Leave out %s and go on with the rest?' % x.name, parent=root): break
                    continue
            r = Row(n, x.kid, x.turn, x.note, copy=x.copy, state='NEW', ver=x.ver, hint=x.hint); w.rows.append(r); new.append(r)
        if new: touch(); w.right = new[-1]; reveal(new); status.set('%d part%s on the list. Save the library to keep %s.' % (len(new), '' if len(new) == 1 else 's', 'it' if len(new) == 1 else 'them'))
    def apply():
        q = w.pic and changed() and fields()
        if not q: return
        r = w.edit; d = named(q[0])
        if d and d is not r: messagebox.showinfo('KIC2ORC', '%s is already the name of another part in the library.' % q[0], parent=root); return
        r.change('REVERT' if r.state == 'REVERT' else 'CHANGED', q[0], w.id, w.turn, q[1], w.text, ver_now())
        if r.back and r.state == 'CHANGED' and r.key() == r.back[:4]: r.undo()          # changed back again
        touch(); reveal([r]); chosen(force=True); status.set('%s will be changed when the library is saved.' % r.name)
    def delete():
        s = picked_rows()
        if not s or w.busy: return
        one = s[0] if len(s) == 1 else None
        if all(r.state == 'DELETE' for r in s) or one and one.state in ('CHANGED', 'REVERT'):
            for r in s:
                n = r.back[0] if r.back else r.name; d = named(n)
                if d and d is not r: messagebox.showinfo('KIC2ORC', 'The name %s has been given to another part.' % n, parent=root); return
                r.undo()
            said = 'Back to how it was.'
        else:
            for r in s:
                if r.old is None: w.rows.remove(r)
                elif r.back and named(r.back[0]) not in (None, r): messagebox.showinfo('KIC2ORC', 'The name %s has been given to another part.' % r.back[0], parent=root)
                else: r.undo(); r.state = 'DELETE'
            said = '%d part%s will be deleted when the library is saved.' % (sum(r.state == 'DELETE' for r in s), '' if len(s) == 1 else 's') if w.lib else 'Taken off the list.'
        w.saved = not any(r.state for r in w.rows); fill(s)
        if w.side == 'right' and w.edit in w.rows: chosen(force=True)
        status.set(said)
    def duplicate():
        s = picked_rows()
        if len(s) != 1 or w.busy: return
        r = s[0]; n = ask_name('Duplicate', 'Name for the copy of %s:' % r.name, r.name)
        if not n: return
        made = r.state in ('CHANGED', 'REVERT') or r.old is None and not r.copy
        c = Row(n, r.kid, r.turn, r.note, copy=None if made else r.copy or (w.lib, r.old), state='NEW', text=r.text, ver=r.ver, hint=r.hint)
        w.rows.insert(w.rows.index(r)+1, c); touch(); reveal([c]); status.set('%s is on the list. Save the library to keep it.' % n)
    def revert():
        s = picked_rows()
        if len(s) != 1 or s[0].kid or not s[0].hint or w.busy: return
        r = s[0]; kid, turn, _, nt = r.hint
        def done(text, err):
            if not text: return oops(err or 'KiCad %s does not have %s' % (w.src.version, kid))
            try: convert(text, r.name, turn=turn)
            except Refuse as e: return oops('%s: %s' % (kid, e))
            r.change('REVERT', r.name, kid, turn, nt, text, w.src.version); touch(); fill([r]); chosen(force=True); status.set('%s goes back to KiCad when the library is saved. Its hand edit is lost then; Undo keeps it.' % r.name)
        need(kid, done)
    def clear():
        if w.busy or not leave_it('Clear'): return
        w.rows, w.lib, w.path, w.saved, w.right, w.sort, w.only = [], None, None, True, None, None, False; pick.set(''); w.cmp = None; details(); fill([]); empty(); status.set('Cleared. No file was changed.')
    def leave_it(what): return w.saved or messagebox.askyesno('KIC2ORC', 'The list on the right has changes that are not saved.\n%s anyway?' % what, icon='warning', default='no', parent=root)

    def choose(text, options):
        """a question with its own words on the buttons -> which one, or None"""
        t = tk.Toplevel(root); t.title('KIC2ORC'); t.transient(root); t.resizable(False, False); got = [None]
        ttk.Label(t, text=text, wraplength=int(400*big), justify='left', padding=16).pack(); f = ttk.Frame(t, padding=(16, 0, 16, 14)); f.pack(fill='x')
        def end(i): got[0] = i; t.destroy()
        for i, o in reversed(list(enumerate(options))): ttk.Button(f, text=o, command=lambda i=i: end(i)).pack(side='right', padx=(6, 0))
        t.bind('<Escape>', lambda e: t.destroy()); t.update_idletasks(); t.geometry('+%d+%d' % (root.winfo_rootx()+(root.winfo_width()-t.winfo_reqwidth())//2, root.winfo_rooty()+(root.winfo_height()-t.winfo_reqheight())//3)); t.grab_set(); t.focus_set(); root.wait_window(t); return got[0]
    w.choose = choose

    # files
    def ask_file(ttl, ext, what, start, ask=True, at='work'):
        p = filedialog.asksaveasfilename(parent=root, title=ttl, defaultextension=ext, initialfile=start, initialdir=folders.get(at), filetypes=[(what, '*'+ext)], confirmoverwrite=False)
        if not p: return None
        d, f = os.path.split(p); f = dos(os.path.splitext(f)[0]) + ext; p = os.path.join(d, f)      # DOS names
        if ask and os.path.exists(p) and not messagebox.askyesno('KIC2ORC', '%s already exists. Everything in it will be replaced.\n\nReplace it?' % f, icon='warning', default='no', parent=root): return None
        folders.used(at, p); return p
    def open_file(ttl, kinds, at):
        p = filedialog.askopenfilename(parent=root, title=ttl, initialdir=folders.get(at), filetypes=kinds + [('All files', '*')])
        if p: folders.used(at, p)
        return p
    def save_fp(row=None):
        """row: from the right-hand list; without one, what the middle shows"""
        if w.busy: return
        if row is w.edit and w.side == 'right': row = None
        x = row or (w.edit if w.side == 'right' else w.orc[int(hits.selection()[0])] if w.orc and hits.selection() else None); dr = []
        if x is not None and (x.copy or x.old is not None and x.state in ('', 'DELETE')) and not (row is None and changed()): n = x.name; f, i = x.copy or (w.lib, x.old)
        else:
            f = None
            if row is None:
                q = w.pic and w.id and fields()
                if not q: return
                n, job = q[0], (w.text, w.turn, q[1], ver_now(), w.id)
            else: n, job = row.name, (row.text, row.turn, row.note, row.ver, row.kid)
        p = ask_file('Save one part', '.FP', 'OrCAD part', dos(n) + '.FP')
        if not p: return
        try:
            if f: g = OrcadFile(merge(blank(), [Copy(n, f, i)], '')[0]) if f.parts[i][0] != n else f; data = g.single(0 if g is not f else i)
            else: data, _, dr = convert(job[0], n, turn=job[1], extra=job[2], version=job[3], kid=job[4])
            with open(p, 'wb') as h: h.write(data)
            if not f: credit_file(os.path.dirname(p))
        except (Refuse, Stop, OSError) as e: return oops(str(e))
        miss = [d for d in dr if d not in TABLE]; status.set('Saved ' + p)
        if miss: messagebox.showinfo('KIC2ORC', 'Saved %s\n\nMake sure drill %s is in the PCB386+ drill list.' % (os.path.basename(p), ', '.join('%.4f"' % (d/1e6) for d in miss)), parent=root)
    same = lambda a, b: os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
    def show_lib(o, p):
        """the open library becomes the list on the right"""
        w.lib, w.path, w.rows, w.right, w.saved, w.only = o, p, lib_rows(o), None, True, False; fill([]); details()
        if w.side == 'right': empty()
    def pending():
        """what the next save will do, in words"""
        n = lambda s, f=lambda r: True: sum(1 for r in w.rows if r.state == s and f(r)); L = []
        for k, t in ((n('NEW'), 'new'), (n('CHANGED'), 'changed'), (n('DELETE', lambda r: r.kid), 'deleted')):
            if k: L.append('%d %s' % (k, t))
        a, b = n('REVERT'), n('DELETE', lambda r: not r.kid)
        if a: L.append('%d REVERTED, hand edit%s lost' % (a, '' if a == 1 else 's'))
        if b: L.append('%d of your own or hand-edited parts DELETED, KiCad cannot give %s back' % (b, 'it' if b == 1 else 'them'))
        return L
    def write(p, plan, said, base=None, was=None):
        """plan gives the parts, in a thread; the old file is only replaced once the new one checks out"""
        old, here = w.lib, w.lib and same(p, w.path); had = os.path.exists(p)
        def go():
            data, sizes = merge(base or old or blank(), plan(), ''); put(p, data, was or (old.d if here else None)); credit_file(os.path.dirname(p)); return OrcadFile(data), sizes
        def done(r, err):
            w.busy = False; buttons()
            if err: status.set('Nothing was changed.'); return oops(err)
            show_lib(r[0], p); status.set('Saved ' + p); bak = os.path.splitext(p)[0] + '.BAK'
            messagebox.showinfo('KIC2ORC', said + ('\n\nThe old one is kept as %s' % os.path.basename(bak) if had else '') + ('\n\nDrills used by the new parts: ' + ', '.join('%.4f"' % (d/1e6) for d in sorted(r[1])) if r[1] else ''), parent=root)
        w.busy = True; buttons(); work(go, done)
    def save_lib():
        if w.busy: return
        live = [r for r in w.rows if r.state != 'DELETE']
        if not live: messagebox.showinfo('KIC2ORC', 'That would leave the library empty, so it is not saved.', parent=root); return
        p = ask_file('Save the library', '.MLB', 'OrCAD library', os.path.basename(w.path) if w.lib else 'KICAD.MLB', False, 'lib')
        if not p: return
        f = os.path.basename(p); L = pending(); keep = sum(1 for r in live if not r.state)
        if w.lib and same(p, w.path):
            if not L: status.set('There is nothing to save.'); return
            if not messagebox.askyesno('KIC2ORC', 'Save %s?\n\n%s%s' % (f, '\n'.join(L), '\n%d left exactly as %s' % (keep, 'it is' if keep == 1 else 'they are') if keep else ''), parent=root): return
        elif os.path.exists(p):
            try: F = read_library(p)
            except Stop as e: return oops(str(e) + '\nNothing was saved. Use another name.')
            there = {q[0]: (q[4], q[1]) for q in F.rows()}; own = [n for n in there if not there[n][1]]; both = [r for r in live if r.name in there]
            stay = [r.name for r in both if not there[r.name][1]]; swap = [r for r in both if there[r.name][1]]; new = [r for r in live if r.name not in there]
            t = '%s already exists, with %s. There %s %d on the right.\n\n' % (f, n_parts(len(there)), 'is' if len(live) == 1 else 'are', len(live))
            t += 'Merge:  %d added, %d replaced, %d kept as they are.' % (len(new), len(swap), len(there)-len(swap))
            if stay: t += '\nKept because %s your own or edited by hand, although the name is also on the right: %s' % ('it is' if len(stay) == 1 else 'they are', ', '.join(stay[:6]) + (' and %d more' % (len(stay)-6) if len(stay) > 6 else ''))
            t += '\n\nOverwrite:  the library becomes the %d on the right, and nothing else.' % len(live)
            if own: t += '\n%s in it now %s your own or edited by hand, and KiCad cannot give %s back.' % (n_parts(len(own)), 'is' if len(own) == 1 else 'are', 'it' if len(own) == 1 else 'them')
            t += '\n\nEither way the old one is kept as %s.' % (os.path.splitext(f)[0] + '.BAK')
            opts = (['Merge'] if new or swap else []) + ['Overwrite', 'Cancel']; a = w.choose(t, opts); a = opts[a] if a is not None else 'Cancel'
            if a == 'Cancel': return status.set('Nothing was saved.')
            if a == 'Merge':
                lib = w.lib
                def plan():
                    c = lambda r: (lambda q: Copy(r.name, lib, q) if isinstance(q, int) else q)(r.plan()); put_in = {there[r.name][0]: r for r in swap}
                    return [c(put_in[i]) if i in put_in else i for i in range(len(F.parts))] + [c(r) for r in new]
                status.set('Building the library...'); return write(p, plan, '%d added, %d replaced, %d kept in %s' % (len(new), len(swap), len(there)-len(swap), f), F, F.d)
            status.set('Building the library...'); return write(p, lambda: [r.plan() for r in live], '%s in %s' % (n_parts(len(live)), f), None, F.d)
        status.set('Building the library...'); write(p, lambda: [r.plan() for r in live], '%d part%s in %s' % (len(live), '' if len(live) == 1 else 's', f))
    def update_lib():
        """make every KiCad part again; the specials stay as they are"""
        if w.busy or not w.src or not w.lib: return
        live = [r for r in w.rows if r.state != 'DELETE']; k = [r for r in live if r.kid]; v, was, L = w.src.version, w.lib.release(), pending()
        stay = left_alone([(r.name, r.note) for r in live if not r.kid]); up = lambda t: '%d part%s %s KiCad%s' % (len(k), '' if len(k) == 1 else 's', t, ' '+v if v else '')
        if not messagebox.askyesno('KIC2ORC', 'Update %s?\n\n%s%s%s' % (os.path.basename(w.path), '\n'.join([up('updated from')] + stay), '\n\nThe library is on KiCad %s now.' % was if was and v and was != v else '', '\n\nThese are waiting, and are saved too:\n' + '\n'.join(L) if L else ''), parent=root): return
        src = w.src
        def plan():
            got = src.fetch(sorted({ids(r.kid) for r in k})); lost = [r for r in k if ids(r.kid) not in got]
            if lost: raise Stop('KiCad %s does not have:\n%s\nNothing was changed.' % (v or 'library', '\n'.join('  %s  %s' % (r.name, r.kid) for r in lost[:20])))
            return [(r.name, r.kid, got[ids(r.kid)][1], r.turn, r.note, v) if r.kid else r.plan() for r in live]
        status.set('Getting the parts from KiCad and building the library...'); write(w.path, plan, '\n'.join([up('updated from')] + stay))
    def load_lib(p, carry=(), switch=True):
        try: o = read_library(p)
        except Stop as e: return oops(str(e))
        v = o.release()
        if switch and v and not w.zip and not version and w.src and v != w.src.version: return connect(v, None, lambda: load_lib(p, carry), True, lambda: load_lib(p, carry, False))      # stay on the library's own release
        show_lib(o, p); red = sum(1 for r in w.rows if not r.kid); status.set('%s: %d parts%s.' % (os.path.basename(p), len(w.rows), ', %d in red are your own or edited by hand' % red if red else ''))
        out = [r.name for r in carry if named(r.name)]; new = [r for r in carry if r.name not in out]; w.rows += new
        if new: touch(); reveal(new); status.set('%d part%s added to %s in blue. Save the library to keep %s.' % (len(new), '' if len(new) == 1 else 's', os.path.basename(p), 'it' if len(new) == 1 else 'them'))
        if out: messagebox.showwarning('KIC2ORC', 'Left out, because %s already has parts by these names:\n\n%s' % (os.path.basename(p), '\n'.join(out[:20]) + ('\n...' if len(out) > 20 else '')), parent=root)
    def open_lib():
        if w.busy: return
        new = [r for r in w.rows if r.state == 'NEW']; other = sum(1 for r in w.rows if r.state not in ('', 'NEW')); carry = ()
        if new:
            a = w.choose('%d part%s in blue on the right %s not saved in a library yet.%s' % (len(new), '' if len(new) == 1 else 's', 'is' if len(new) == 1 else 'are', '\n\n%d other change%s to %s would be lost.' % (other, '' if other == 1 else 's', os.path.basename(w.path)) if other else ''), ('Add to the one I open', 'Drop', 'Cancel'))
            if a not in (0, 1): return
            carry = new if a == 0 else ()
        elif not leave_it('Open another'): return
        p = open_file('Open a library to work on', [('OrCAD library', '*.MLB *.mlb')], 'lib')
        if p: load_lib(p, carry)
    def use_net():
        if w.busy or not w.orc and not w.zip and w.src: return buttons()
        if w.orc and not w.zip and w.src: w.orc = None; left_heads(); seek.set(''); search(); status.set('%d KiCad parts to choose from.' % len(w.names)); return empty() if w.side == 'left' else None
        connect(version)
    def use_zip():
        if w.busy: return
        p = open_file('Use a downloaded KiCad library', [('KiCad library zip', '*.zip *.ZIP')], 'work')
        if p:
            if w.side == 'left': empty()
            connect(None, p)
        else: buttons()
    def use_orc():
        if w.busy: return
        p = open_file('Take parts from an OrCAD library or a single .FP', [('OrCAD library or part', '*.MLB *.mlb *.FP *.fp')], 'lib')
        if p: load_orc(p)
        else: buttons()
    def load_orc(p):
        try:
            with open(p, 'rb') as f: o = OrcadFile(f.read())
            if not o.sound(): raise Stop('This file is damaged.')
            x = lib_rows(o, copy=True); n = [sum(1 for t, _, _ in o.kids(a+8+172, a+n) if t == 0xA) for _, a, n in o.parts]
        except (OSError, Stop, struct.error, IndexError, KeyError) as e: return oops('%s\n%s' % (os.path.basename(p), e))
        w.orc, w.orc_path, w.pins = x, p, n; left_heads(); seek.set(''); search(); status.set('%s is only read here; nothing in it is changed.' % os.path.basename(p))
        if w.side == 'left': empty()
    def save_list():
        p = ask_file('Save the parts list', '.TXT', 'Parts list', 'MYPARTS.TXT')
        if not p: return
        v = [r.ver for r in w.rows if r.kid and r.ver]; v = max(sorted(set(v)), key=v.count) if v else ''
        try:
            with open(p, 'w', encoding='utf-8', newline='\r\n') as f: f.write(list_text([r.key() for r in w.rows if r.state != 'DELETE'], v))
        except OSError as e: return oops(str(e))
        w.saved = w.saved or not w.lib and all(r.kid for r in w.rows); status.set('Saved ' + p)      # a list cannot hold your own parts
    def load(p):
        try: rows, bad, v = read_list(p, True)
        except Stop as e: return oops(str(e))
        if v and not w.zip and w.src.version and v != w.src.version: return connect(v, None, lambda: load(p), True)
        want = {r[1]: ids(r[1]) for r in rows}; src = w.src
        def go():
            got, no = src.fetch(sorted(set(want.values()))), {}
            for nm, kid, t, x in rows:
                try:
                    if got.get(want[kid]): convert(got[want[kid]][1], nm, turn=t)
                except Refuse as e: no[nm] = str(e)
            return got, no
        def done(r, err):
            w.busy = False; buttons()
            if err: return oops(err)
            got, no = r; new = []
            for nm, kid, t, x in rows:
                g = got.get(want[kid])
                if not g: bad.append('%s: KiCad has no %s' % (nm, kid)); continue
                if named(nm): bad.append('%s: that name is already in the library' % nm); continue
                if nm in no: bad.append('%s: %s' % (nm, no[nm])); continue
                k = want[kid][0]+':'+g[0]; q = Row(nm, k, t, clean(x), state='NEW', text=g[1], ver=src.version); w.rows.append(q); new.append(q)
            if new: touch(); w.saved = not w.lib and len(new) == len(w.rows)
            fill([]); status.set('%d parts read from %s.' % (len(new), os.path.basename(p)))
            if bad: messagebox.showwarning('KIC2ORC', '%d parts read. Not read:\n\n%s' % (len(new), '\n'.join(bad[:20]) + ('\n...' if len(bad) > 20 else '')), parent=root)
        w.busy = True; buttons(); status.set('Getting %d parts from KiCad...' % len(want)); work(go, done)
    def open_list():
        if not w.src or w.busy: status.set('Still working, try again in a moment.'); return
        p = open_file('Add the parts on a list', [('Parts list', '*.TXT *.txt')], 'work')
        if p: load(p)
    def leave():
        if not leave_it('Close'): return
        w.closed = True; root.destroy()

    b_net.configure(command=use_net); b_zip.configure(command=use_zip); b_orc.configure(command=use_orc)
    b_turn.configure(command=turn); b_cmp.configure(command=compare); b_det.configure(command=lambda: details(True)); b_t2.configure(command=turn); b_stop.configure(command=compare); b_add.configure(command=add); b_fp.configure(command=save_fp)
    b_del.configure(command=delete); b_dup.configure(command=duplicate); b_rev.configure(command=revert); b_one.configure(command=lambda: save_fp(picked_rows()[0])); b_only.configure(command=only); b_clear.configure(command=clear)
    b_mlb.configure(command=open_lib); b_lib.configure(command=save_lib); b_open.configure(command=open_list); b_list.configure(command=save_list); b_up.configure(command=update_lib)
    def quick(e=None):
        """double-click or Enter on the left: straight across"""
        if e is not None and e.type == tk.EventType.ButtonPress and hits.identify_region(e.x, e.y) != 'cell': return
        s = hits.selection()
        if not s or w.busy: return
        if w.orc or w.side == 'left' and w.pic and w.id and w.id == folder(w.hits[int(s[0])])+':'+base(w.hits[int(s[0])]): return add()
        p = w.hits[int(s[0])]; w.auto = folder(p)+':'+base(p); picked()         # still on its way: add it when it arrives
    hits.bind('<Double-Button-1>', quick); hits.bind('<Return>', quick); lib_t.bind('<Delete>', lambda e: delete())
    def first(*_):
        search(); g = hits.get_children()
        if g: hits.selection_set(g[0]); hits.focus(g[0]); hits.focus_set()
    box.bind('<Return>', first); en.bind('<Return>', add); eo.bind('<Return>', add); root.protocol('WM_DELETE_WINDOW', leave)
    v = version
    if listfile and not v:
        try: v = read_list(listfile, True)[2]
        except Stop: root.destroy(); raise
    if libfile:
        try: v = v or read_library(libfile).release()
        except Stop: root.destroy(); raise
    def begin():
        if listfile: load(listfile)
    left_heads(); side_note(); box.focus_set(); buttons()
    if libfile: load_lib(libfile)                           # it is on this computer, so it does not wait for the site
    connect(v, lib, begin); poll()
    root.kic = locals()
    return root

def open_window(*a):
    try: import tkinter
    except ImportError: raise Stop('The window needs tkinter, which this Python does not have. The command line works without it: python kic2orc.py -h')
    try: root = window(*a)
    except tkinter.TclError as e: raise Stop('Cannot open a window here: %s' % e)
    root.mainloop(); return 0

def main(a):
    if not a: TABLE[:] = read_table(drill_file()) if drill_file() else []; return open_window()
    if a[0] in ('-h', '--help', '/?'): print(__doc__); return 0
    opt = {'-n': None, '-o': '.', '-r': '0', '-t': '', '-l': None, '-v': None, '-b': None, '-a': None, '-u': None, '-x': None}; yes = '-y' in a; win = '-w' in a; a = [x for x in a if x not in ('-y', '-w')]; rest = []; i = 0
    TABLE[:] = read_table(drill_file()) if drill_file() else []
    given = set()
    while i < len(a):
        if a[i] in opt:
            if i+1 >= len(a): print(a[i], 'needs a value'); return 2
            opt[a[i]] = a[i+1]; given.add(a[i]); i += 2
        elif a[i].startswith('-') and not os.path.exists(a[i]): raise Stop('There is no option %s. For help:  python kic2orc.py -h' % a[i])
        else: rest.append(a[i]); i += 1
    if opt['-r'] not in ('0', '90', '180', '270'): raise Stop('-r must be 90, 180 or 270')
    for x in ('-n', '-r', '-t'):
        if x in given and (win or any(opt[q] for q in ('-l', '-u', '-x'))): raise Stop('%s is for a single part. In a list, each line has its own name, turn and note.' % x)
    def mlb(p):
        q = p if p.lower().endswith('.mlb') else p + '.MLB'
        if not os.path.isfile(q): raise Stop('Library not found: ' + q)
        return q
    if win:
        m = [x for x in rest if x.lower().endswith('.mlb')]; rest = [x for x in rest if x not in m]
        return open_window(rest[0] if rest else None, opt['-v'], opt['-o'] if opt['-o'] != '.' else None, opt['-l'], mlb(m[0]) if m else None)
    if opt['-u']: return update(mlb(opt['-u']), rest[0] if rest else None, opt['-v'])
    if opt['-x']:
        o = read_library(mlb(opt['-x'])); rows = o.rows(); p = os.path.join(opt['-o'], dos(os.path.splitext(os.path.basename(opt['-x']))[0]) + '.TXT'); n = sum(1 for r in rows if r[1])
        if os.path.exists(p) and not yes: raise Stop(p + ' already exists. Add -y to replace it.')
        with open(p, 'w', encoding='utf-8', newline='\r\n') as f: f.write(list_text(rows, o.release()))
        print('%s: %d KiCad parts. %d others, your own or edited by hand, are named at the end' % (p, n, len(rows)-n)); return 0
    if opt['-a'] and opt['-b']: raise Stop('Use -a to add to a library that is there, or -b to build a new one, not both.')
    if opt['-a']: opt['-a'] = mlb(opt['-a'])
    if opt['-l']: return batch(opt['-l'], rest[0] if rest else None, opt['-o'], opt['-v'], opt['-b'], yes, opt['-a'])
    if opt['-b']: raise Stop('-b builds a library from a list, so it needs -l too:  python kic2orc.py -l TOP100.TXT -b KICAD')
    if not rest: print(__doc__); return 2
    src = None
    if rest[0].endswith('.kicad_mod') and os.path.isfile(rest[0]): item = rest[0]
    else:
        src = Local(rest.pop(0)) if os.path.isdir(rest[0]) or rest[0].lower().endswith('.zip') else GitLab(opt['-v'])
        words = [y for w in rest for y in w.lower().split('*') if y]
        if not words: raise Stop('What part? For example:  python kic2orc.py SOT-23')
        print('Using', src.title())
        hits = [p for p in src.index() if all(w in (folder(p)+' '+base(p)).lower() for w in words)]
        q = ' '.join(words); hits.sort(key=lambda p: (base(p).lower() != q, not base(p).lower().startswith(q), len(base(p)), p))
        if not hits: print('Nothing matches', q); return 1
        if len(hits) == 1 or (yes and base(hits[0]).lower() == q): item = hits[0]
        else:
            for n, p in enumerate(hits[:40], 1): print('%3d  %-60s %s' % (n, base(p), folder(p)))
            if len(hits) > 40: print('     ... %d more; add another word to narrow it down' % (len(hits)-40))
            s = ''
            if sys.stdin.isatty(): s = input('Number to convert (Enter = quit): ').strip()
            if not s: return 0
            if not s.isdigit() or not 1 <= int(s) <= min(40, len(hits)): print('Not on the list.'); return 1
            item = hits[int(s)-1]
    k = base(item); name = opt['-n']
    if not name:
        d = k.split('_')[0] if len(k) > 16 else k
        name = d if yes or not sys.stdin.isatty() else (input('OrCAD module name [%s]: ' % d).strip() or d)
    name = name.upper()
    if src: text = src.read(item)
    else: text = kicad_file(item)
    if not text: raise Stop('KiCad no longer has ' + item)
    kid = folder(item)+':'+k if src and folder(item) else ''
    if opt['-a']: return add_to(opt['-a'], [(name, kid, text, int(opt['-r']), opt['-t'])], src.version if src else '', yes)
    try: data, notes, drills = convert(text, name, turn=int(opt['-r']), extra=opt['-t'], version=src.version if src else '', kid=kid)
    except Refuse as e: print('NOT CONVERTED %s: %s' % (k, e)); return 1
    os.makedirs(opt['-o'], exist_ok=True); out = os.path.join(opt['-o'], dos(name) + '.FP')
    if os.path.exists(out) and not yes:
        if not sys.stdin.isatty(): raise Stop(out + ' is already there. Add -y to replace it.')
        if input(out + ' exists. Replace it? (y/n) ').strip().lower() != 'y': return 0
    with open(out, 'wb') as f: f.write(data)
    credit_file(opt['-o'])
    print('\n%s  ->  %s   (module %s)' % (k, out, name))
    for n in notes: print('  ECO 2 note:', n)
    for d in drills:
        if TABLE and d in TABLE: print('  Drill %.4f" is in your DRILL.FP' % (d/1e6))
        else: print('  Make sure drill %.4f" is in the PCB386+ drill list (shows as %.4f in mm). If the Drill Diameter box is blank, add it.' % (d/1e6, mm(d)))
    return 0
if __name__ == '__main__':
    for x in (sys.stdout, sys.stderr):
        if hasattr(x, 'reconfigure'): x.reconfigure(errors='replace')      # a name this screen cannot show is no reason to stop
    try: sys.exit(main(sys.argv[1:]))
    except Stop as e: print(e); sys.exit(2)
    except KeyboardInterrupt: print('\nStopped.'); sys.exit(2)
    except OSError as e: print('Cannot use %s: %s' % (e.filename or 'a file', e.strerror or e)); sys.exit(2)
    except Exception as e: print('Something went wrong that should not have: %s: %s\nPlease report this, with the command you typed.' % (type(e).__name__, e)); sys.exit(2)
