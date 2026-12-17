import type { Adventure } from './types'

export const reef: Adventure = {
  id: 'reef',
  title: '月牙礁追影',
  role: '水下摄影师',
  difficulty: 2,
  intro:
    '月牙礁摄影赛决赛，海面下出现了一道熟悉的白纹。认出两年没露面的海龟「小弦」，用三张照片讲完它的归途。',
  ending:
    '三幅照片在码头亮起，老看守一眼就认出了小弦。你拿到最佳叙事奖，奖牌背面刻着一道白月牙，旁边还有一颗小小的斑点。',
  stages: [
    {
      title: '旧照里的暗号',
      task: '核对背甲花纹，把镜头对准小弦。',
      speaker: '两年前的照片与观测记录',
      mode: 'read',
      kind: 'pick',
      cet4: {
        lines: [
          'In the old photo, our turtle had two dark spots next to a white mark shaped like a crescent.',
          'Only one spot is still visible. The shape and color of the larger mark have not changed.'
        ],
        options: ['白月牙和两个深斑', '白星和一个深斑', '白月牙和一个深斑', '只有白月牙'],
        answer: [2],
        hint: '先找旧照里的白色图案，再看现在还能看见几个深斑。',
        why: '白月牙的形状没变，两个深斑如今只看得见一个。小弦游出了鱼群，领航员正在呼叫你。',
        words: { spots: '斑点', crescent: '月牙形', visible: '看得见的' }
      },
      cet6: {
        lines: [
          'Two apparent spots interrupt the white crescent in our oldest photograph. Another print, taken from the same angle, shows an uninterrupted curve and a single dot just below it.',
          'The photographer later confirmed that both marks on the curve were dust on the lens. The dot beneath it was genuine.'
        ],
        options: [
          '月牙完整，下方有斑',
          '月牙断两处，下方有斑',
          '月牙完整，下方无斑',
          '月牙断两处，下方无斑'
        ],
        answer: [0],
        hint: '把镜头灰尘造成的两个假斑点和月牙下方的斑点分开看。',
        why: '月牙上两处缺口都是镜头上的灰尘。完整白纹下的真斑点确认了小弦的身份，对讲机也响了。',
        words: {
          apparent: '看似存在的',
          uninterrupted: '连续完整的',
          lens: '镜头',
          genuine: '真实的'
        }
      }
    },
    {
      title: '临时改道',
      task: '按对讲中最后确认的路线，依次标出三个取景点。',
      speaker: '摄影师与领航员的对讲',
      mode: 'listen',
      kind: 'order',
      cet4: {
        lines: [
          'Are we starting at the stone arch and ending at the sandbank?',
          'The water at the sandbank is too cloudy. Start at the grass bed. The stone arch comes right after it.',
          'Then we will finish at the old pier. I will mark those three stops.'
        ],
        options: ['石拱门', '浅沙洲', '海草床', '旧栈桥'],
        answer: [2, 0, 3],
        hint: '第一句是在确认原计划。留意领航员说哪里水太浑，以及新的起点。',
        why: '浅沙洲的水太浑，改从海草床出发，接着经过石拱门，最后到旧栈桥。海草间露出了小弦的背甲。',
        words: { arch: '拱门', sandbank: '沙洲', cloudy: '浑浊的', pier: '栈桥' }
      },
      cet6: {
        lines: [
          'The original route took us from the grass bed to the stone arch and then to the old pier. Does that still stand?',
          'Keep the pier as our destination. Substitute the sandbank for the grass bed and move the arch to the beginning.',
          'Understood. The new location goes between the other two. I will pass that on.'
        ],
        options: ['石拱门', '浅沙洲', '海草床', '旧栈桥'],
        answer: [0, 1, 3],
        hint: '听清 substitute A for B 中留下的是哪一处。终点不变，石拱门提前。',
        why: '用浅沙洲替换海草床，再把石拱门移到首站。你先赶到拱门，远处是沙洲，尽头是旧栈桥。',
        words: { route: '路线', destination: '目的地', substitute: '用……替换', location: '地点' }
      }
    },
    {
      title: '双格镜头盒',
      task: '镜头盒只有两格。为首站选一枚广角镜头和一枚近摄镜头。',
      speaker: '首站拍摄单与器材记录',
      mode: 'read',
      kind: 'multi',
      cet4: {
        lines: [
          'The grass bed must fit into a single picture. Pick a wide lens that covers at least ninety degrees.',
          'For the shell pattern, choose a lens that can focus on the turtle from just twenty centimeters away.'
        ],
        options: [
          '广角 · 视野 80°',
          '广角 · 视野 100°',
          '近摄 · 最近 30 厘米',
          '近摄 · 最近 15 厘米'
        ],
        answer: [1, 3],
        hint: '视野要够宽。拍摄距离是 20 厘米，镜头的最近对焦距离必须小于或等于它。',
        why: '100° 的广角能收进整片海草床，最近 15 厘米的镜头能在 20 厘米处对焦。第一张全景照到手了。',
        words: { covers: '覆盖', degrees: '度', pattern: '花纹', focus: '对焦' }
      },
      cet6: {
        lines: [
          'The stone arch fills a frame of eighty degrees. Anything wider brings the orange flags into view. The jury has asked us to keep them out.',
          'Either close lens will focus at the required distance. Leave the one with the shorter minimum distance for the team photographing tiny shells.'
        ],
        options: [
          '广角 · 视野 80°',
          '广角 · 视野 100°',
          '近摄 · 最近 30 厘米',
          '近摄 · 最近 15 厘米'
        ],
        answer: [0, 2],
        hint: '画面边缘不能露出旗子。第二条中，哪枚镜头要留给另一支队伍？',
        why: '80° 刚好框住拱门，15 厘米的近摄镜头要让给拍贝壳的队伍。你用余下的镜头核对花纹，收下首张全景。',
        words: { frame: '取景画面', jury: '评审团', required: '所需的', minimum: '最小的' }
      }
    },
    {
      title: '光影交界',
      task: '第二站的连拍只留一帧。按照搭档的描述选择光影位置。',
      speaker: '摄影师与搭档的水下通话',
      mode: 'listen',
      kind: 'pick',
      cet4: {
        lines: [
          'I have several shots under the arch. Shall I keep the one with the whole turtle in sunlight?',
          'Keep the next one. Its head is already in shadow, but its tail is still in the sun.',
          'I see it now. What a lovely moment!'
        ],
        options: ['头尾都在亮处', '头在暗处，尾巴见光', '头在亮处，尾巴在暗处', '头尾都在暗处'],
        answer: [1],
        hint: '搭档要的是下一帧。注意 already 和 still 分别描述哪个部位。',
        why: '头已进入拱门的阴影，尾巴还留在阳光下。第二张照片定格了小弦穿过光影边界的一瞬。',
        words: { shots: '拍下的照片', sunlight: '阳光', shadow: '阴影', tail: '尾巴' }
      },
      cet6: {
        lines: [
          'Over the sandbank, I nearly chose the frame where the turtle is completely hidden in the shadow of the boat. Which one would you keep?',
          'The moment just after its head emerges into the sunlight. By the time the tail follows, the reflection from the sand has erased the pattern.',
          'I will mark the frame before the glare takes over.'
        ],
        options: ['头尾都在亮处', '头在暗处，尾巴见光', '头在亮处，尾巴在暗处', '头尾都在暗处'],
        answer: [2],
        hint: '小弦正从船影里游出来。哪一部分已经见光，哪一部分见光时就太晚了？',
        why: '小弦刚探出头，尾巴还在船影中。再晚一帧，沙洲反光就会淹没月牙纹。第二张入选。',
        words: { emerges: '露出', reflection: '反光', erased: '使看不清', glare: '刺眼的强光' }
      }
    },
    {
      title: '栈桥下的三秒',
      task: '剔除拍到另一只海龟的照片，再按拍摄时间从早到晚排好三帧。',
      speaker: '栈桥观测日志与连拍记录',
      mode: 'read',
      kind: 'order',
      cet4: {
        lines: [
          'At the pier, every frame except the one by the anchor shows the same white crescent.',
          'Our turtle passed the rope before the post. It reached the steps after leaving both behind.'
        ],
        options: ['台阶旁', '木桩旁', '锚边', '缆绳下'],
        answer: [3, 1, 0],
        hint: '先找 except 后面的位置，再判断小弦抵达台阶前先后经过了什么。',
        why: '锚边那只没有月牙。小弦从缆绳下游过木桩，最后到达台阶。台阶旁的照片正好记录了它归来的瞬间。',
        words: { anchor: '船锚', rope: '缆绳', post: '木桩', steps: '台阶' }
      },
      cet6: {
        lines: [
          'The frame beside the post looks convincing until you enlarge it. The pale curve belongs to a shell on the seabed rather than to the turtle.',
          'Of the three remaining frames, the one beside the anchor immediately precedes the rope. The view of the steps is the earliest exposure.'
        ],
        options: ['台阶旁', '木桩旁', '锚边', '缆绳下'],
        answer: [0, 2, 3],
        hint: '放大后有一处月牙纹其实在海底。再定位 earliest 和 immediately precedes。',
        why: '木桩旁的白纹来自海底贝壳。小弦先到台阶，再经过锚，最后钻到缆绳下。你留下了最后一帧作归途照。',
        words: { convincing: '看似可信的', enlarge: '放大', precedes: '先于', exposure: '一次曝光' }
      }
    },
    {
      title: '暗房里的取舍',
      task: '修图前，勾选评委明确允许的两项操作。',
      speaker: '修图师与评委的通话',
      mode: 'listen',
      kind: 'multi',
      cet4: {
        lines: [
          'Can I remove a plastic cup from the corner or crop the photo to hide it?',
          'Cropping is fine, but do not erase objects with a brush. You can also brighten the whole image.',
          'I will leave the color of the shell alone, then.'
        ],
        options: ['裁掉画面边角', '单独改变龟甲颜色', '调亮整张照片', '用画笔涂掉塑料杯'],
        answer: [0, 2],
        hint: '杯子消失的两种方法里，评委只同意一种。再看调亮的是整张照片还是局部。',
        why: '评委允许裁边和整体提亮。你保留了龟甲原色，三张照片顺利通过审核。',
        words: { crop: '裁剪', erase: '抹去', brush: '画笔', brighten: '调亮' }
      },
      cet6: {
        lines: [
          'For the archive category, does the usual permission to crop pictures and brighten shadows still apply?',
          'No. The judges need the original edges and the light exactly as you found it. Rotating the entire frame is acceptable. You may also add a caption below the picture.',
          'I will keep the image itself untouched apart from that turn.'
        ],
        options: ['裁掉画面边角', '旋转整张照片', '调亮暗部', '在照片下加说明'],
        answer: [1, 3],
        hint: '听清评委如何回答开头的提问。要保留原始边缘和明暗，还能做哪两件事？',
        why: '档案组要求保留原始边缘和光线，可以旋转整幅照片，也能在画面下方加说明。三幅作品获准布展。',
        words: { archive: '档案', permission: '许可', rotating: '旋转', caption: '图片说明' }
      }
    },
    {
      title: '三张照片的归途',
      task: '面向展墙，从左到右依次挂好三张入选照片。',
      speaker: '决赛布展单与入口地图',
      mode: 'read',
      kind: 'order',
      cet4: {
        lines: [
          'The photo taken under the pier must hang in the middle. Visitors should first see the frame with only the tail in sunlight.',
          'The entrance is on the left. Visitors walk past the three photos in a straight line toward the exit on the right.'
        ],
        options: ['首站全景照', '光影交界照', '栈桥归途照'],
        answer: [1, 2, 0],
        hint: '从左侧入口走进来，第一眼看到的是哪一站拍的尾巴见光的照片？',
        why: '左侧是尾巴见光的第二站照片，中间挂栈桥归途照，右侧留给海草床全景。评委在你的展墙前停住了脚步。',
        words: { entrance: '入口', straight: '笔直的', exit: '出口' }
      },
      cet6: {
        lines: [
          'The judges want the panorama from the first stop directly between two closer views. Visitors must encounter the turtle’s return to the pier before either of the other photographs.',
          'The floor plan was drawn before the entrance moved. Facing the display, you will now find the entrance on your right and the exit on your left.'
        ],
        options: ['首站全景照', '光影交界照', '栈桥归途照'],
        answer: [1, 0, 2],
        hint: '判断观众从哪一端进来，再把参观先后换算成墙面的左右位置。',
        why: '入口已改到右侧，栈桥归途照挂在最右，全景居中，光影照在左。参观者沿着展墙逆向追溯小弦的归途。',
        words: {
          panorama: '全景照',
          encounter: '遇见，看到',
          display: '展墙，陈列',
          entrance: '入口'
        }
      }
    }
  ]
}
