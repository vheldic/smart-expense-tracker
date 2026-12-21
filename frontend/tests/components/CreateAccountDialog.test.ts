// Dialog „Neues Konto“ (US-01): Eingabeprüfung, 409 → verständliche Meldung, Ergebnis an den Importbereich.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import CreateAccountDialog from '../../src/components/CreateAccountDialog.vue'
import { ApiError, api } from '../../src/api/client'
import { buttonByText, flushPromises, globalConfig } from '../helpers'

// PrimeVue-Dialog teleportiert in den <body>; für den Test reicht ein Platzhalter, der Inhalt und Fußzeile zeigt.
const DialogStub = { template: '<div class="dialog"><slot /><slot name="footer" /></div>' }

function mountDialog() {
  return mount(CreateAccountDialog, {
    props: { visible: true },
    global: { ...globalConfig, stubs: { Dialog: DialogStub } },
  })
}

afterEach(() => vi.restoreAllMocks())

describe('CreateAccountDialog', () => {
  it('Name nur aus Leerzeichen kann nicht gespeichert werden', async () => {
    const wrapper = mountDialog()
    await wrapper.find('input').setValue('   ')
    expect(buttonByText(wrapper, 'Anlegen').element.disabled).toBe(true)
  })

  it('legt das Konto mit getrimmtem Namen an und schließt den Dialog', async () => {
    const created = { id: 'k1', name: 'Girokonto Erste Bank', createdAt: '2026-12-20T10:00:00Z' }
    const createAccount = vi.spyOn(api, 'createAccount').mockResolvedValue(created)
    const wrapper = mountDialog()
    await wrapper.find('input').setValue('  Girokonto Erste Bank  ')
    await buttonByText(wrapper, 'Anlegen').trigger('click')
    await flushPromises()

    expect(createAccount).toHaveBeenCalledWith({ name: 'Girokonto Erste Bank' })
    expect(wrapper.emitted('created')?.[0]).toEqual([created])
    expect(wrapper.emitted('update:visible')?.at(-1)).toEqual([false])
  })

  it('vergebener Name (409) → „Name bereits vergeben.“, Dialog bleibt offen', async () => {
    vi.spyOn(api, 'createAccount').mockRejectedValue(
      new ApiError(409, { code: 'ACCOUNT_NAME_TAKEN', detail: 'Ein Konto mit dem Namen „Giro“ gibt es bereits.' }),
    )
    const wrapper = mountDialog()
    await wrapper.find('input').setValue('Giro')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(wrapper.text()).toContain('Name bereits vergeben.')
    expect(wrapper.emitted('created')).toBeUndefined()
    expect(wrapper.emitted('update:visible')).toBeUndefined()
  })

  it('andere Fehler zeigen die Meldung des Backends', async () => {
    vi.spyOn(api, 'createAccount').mockRejectedValue(
      new ApiError(422, { code: 'VALIDATION_ERROR', detail: 'Der Kontoname darf keine Steuerzeichen enthalten.' }),
    )
    const wrapper = mountDialog()
    await wrapper.find('input').setValue('Giro')
    await buttonByText(wrapper, 'Anlegen').trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('keine Steuerzeichen')
  })
})
