/* jQuery로 필요한 곳만 비동기 처리 (Django 템플릿 + jQuery 조합) */
$(function () {
  // Django CSRF 토큰을 모든 AJAX POST에 자동으로 붙인다
  function getCookie(name) {
    const m = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
    return m ? decodeURIComponent(m.pop()) : '';
  }
  $.ajaxSetup({ headers: { 'X-CSRFToken': getCookie('csrftoken') } });

  // 상세 화면: "다시 분류" → 서버에서 LLM 호출 → 화면 일부만 갱신
  $('#retriage-btn').on('click', function () {
    const $btn = $(this).prop('disabled', true).text('분류 중…');
    const $card = $('#ai-card');
    $.post($card.data('retriage-url'))
      .done(function (d) {
        $card.find('[data-field=category]').text(d.category);
        $card.find('[data-field=priority]').text(d.priority);
        $card.find('[data-field=assigned_team]').text(d.assigned_team);
        $card.find('[data-field=summary]').text(d.summary);
        $card.find('[data-field=automatable]').text(d.automatable ? '예 — ' + d.automation_idea : '아니오');
        let info = d.run.provider + '/' + d.run.model + ' · ' + d.run.latency_ms + 'ms';
        if (d.run.used_fallback) info += ' · LLM 실패로 규칙 대체';
        $('#run-info').text(info);
      })
      .fail(function () { alert('분류에 실패했습니다. 잠시 후 다시 시도해 주세요.'); })
      .always(function () { $btn.prop('disabled', false).text('다시 분류'); });
  });

  // 등록 버튼 중복 클릭 방지 (LLM 응답을 기다리는 동안)
  $('#request-form').on('submit', function () {
    $('#submit-btn').prop('disabled', true).text('AI 분류 중…');
  });

  // 주간 리포트 텍스트 복사
  $('#copy-btn').on('click', function () {
    navigator.clipboard.writeText($('#report-text').text());
    $(this).text('복사됨');
  });
});
