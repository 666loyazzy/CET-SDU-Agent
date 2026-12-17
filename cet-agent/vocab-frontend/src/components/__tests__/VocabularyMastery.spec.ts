import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import VocabularyMastery from '../VocabularyMastery.vue'
import LearningModel from '../LearningModel.vue'
import { masteryBooks, masteryRatio, type VocabularyMasteryStats } from '../vocabularyMasteryMetrics'

const stats: VocabularyMasteryStats = { book: 'cet4', total: 12, mastered: 3, coverage: .99, mapped_entries: 10, matched_catalog: 8, source: { title: '全国大学英语四、六级考试大纲', url: 'https://cet.neea.edu.cn/outline.pdf', edition: 2016 }, counted_by: 'recorded_mastery_mapped_to_syllabus_headword' }
const modelStub = { props: ['stationLevels', 'selectedId', 'active'], emits: ['select'], template: '<div />' }

describe('syllabus mastery books', () => {
  it('uses the supplied total, preserves unmapped entries, and partially lights the next book', () => {
    expect(masteryRatio(stats)).toBe(.25)
    expect(masteryBooks(stats).map(book => book.target)).toEqual([2, 4, 6, 8, 10, 12])
    expect(masteryBooks(stats).map(book => book.level)).toEqual([1, .5, 0, 0, 0, 0])
    expect(masteryBooks({ ...stats, total: 5418, mastered: 5418 }).every(book => book.level === 1)).toBe(true)
    expect(masteryBooks({ ...stats, total: 101 }).at(-1)?.target).toBe(101)
    expect(masteryBooks({ ...stats, total: 3, mastered: 1 }).filter(book => book.available)).toHaveLength(3)
  })

  it('handles missing, empty and invalid counts without a fabricated percentage', () => {
    for (const input of [null, { ...stats, total: 0, mastered: 0 }, { ...stats, mastered: -1 }, { ...stats, mastered: 20 }, { ...stats, total: NaN }]) {
      expect(masteryRatio(input)).toBeNull()
      expect(masteryBooks(input).every(book => book.level === 0)).toBe(true)
    }
  })

  it('keeps raycast and native book buttons synchronized with exact numeric goals and sources', async () => {
    const wrapper = mount(VocabularyMastery, { props: { stats }, global: { stubs: { LearningModel: modelStub } } })
    expect(wrapper.find('h2').text()).toBe('四六级大纲')
    expect(wrapper.find('.mastery-count').text()).toContain('/ 12 词目')
    expect(wrapper.find('[role="progressbar"]').attributes('aria-valuemax')).toBe('12')
    expect(wrapper.text()).toContain('25%')
    await wrapper.setProps({ stats: { ...stats, book: 'cet6', book_progress: { mastered: 2, total: 7 } } })
    expect(wrapper.text()).toContain('六级词库已掌握 2 / 7 词')
    expect(wrapper.text()).toContain('已映射 10 / 12 词目')
    expect(wrapper.find('.mastery-source a').attributes('href')).toBe(stats.source.url)
    const model = wrapper.findComponent(LearningModel)
    expect(model.props('stationLevels')).toEqual([1, .5, 0, 0, 0, 0])
    model.vm.$emit('select', 'lists')
    await wrapper.vm.$nextTick()
    expect(wrapper.find('.mastery-milestone').text()).toContain('再记住 1 词目')
    await wrapper.findAll('.mastery-books button')[5].trigger('click')
    expect(model.props('selectedId')).toBe('speaking')
    expect(wrapper.find('.mastery-milestone').text()).toContain('点亮目标 12 词目')
    await wrapper.setProps({ stats: { ...stats, mastered: 12 }, motion: false })
    expect(model.props('stationLevels')).toEqual([1, 1, 1, 1, 1, 1])
    expect(model.props('active')).toBe(false)
    expect(wrapper.find('.mastery-milestone').text()).toContain('已点亮')
    wrapper.unmount()
  })

  it('keeps unavailable records as missing and offers retry', async () => {
    const wrapper = mount(VocabularyMastery, { props: { stats: null, error: true }, global: { stubs: { LearningModel: modelStub } } })
    expect(wrapper.find('.mastery-count').text()).toContain('—')
    expect(wrapper.find('[role="progressbar"]').exists()).toBe(false)
    await wrapper.find('.mastery-status button').trigger('click')
    expect(wrapper.emitted('retry')).toHaveLength(1)
    expect(wrapper.findAll('.mastery-books button').every(button => button.attributes('disabled') !== undefined)).toBe(true)
    wrapper.unmount()
  })
})
