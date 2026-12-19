import { test } from 'node:test'
import assert from 'node:assert/strict'

import { getFilenameFromContentDisposition } from '../src/api.js'

test('优先使用 filename* 并解码 UTF-8 中文和 emoji', () => {
  const header =
    "attachment; filename=\"article.md\"; filename*=UTF-8''%F0%9F%94%A5AI%E5%86%99%E4%BD%9C.md"
  assert.equal(getFilenameFromContentDisposition(header), '🔥AI写作.md')
})

test('只有普通 filename 时直接返回', () => {
  assert.equal(
    getFilenameFromContentDisposition('attachment; filename="article.md"'),
    'article.md'
  )
})

test('同时存在 filename 与 filename* 时优先 filename*', () => {
  const header =
    "attachment; filename=\"fallback.md\"; filename*=UTF-8''%E9%80%89%E9%A2%98.md"
  assert.equal(getFilenameFromContentDisposition(header), '选题.md')
})

test('空 header 返回空字符串', () => {
  assert.equal(getFilenameFromContentDisposition(''), '')
  assert.equal(getFilenameFromContentDisposition(undefined), '')
})

test('filename* 编码非法时回退到普通 filename', () => {
  const header = "attachment; filename=\"article.md\"; filename*=UTF-8''%E0%A4%A"
  assert.equal(getFilenameFromContentDisposition(header), 'article.md')
})

test('filename* 编码非法且没有普通 filename 时返回空字符串', () => {
  assert.equal(getFilenameFromContentDisposition("attachment; filename*=UTF-8''%E0%A4%A"), '')
})
