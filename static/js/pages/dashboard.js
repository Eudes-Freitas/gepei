(function() {
  var data = JSON.parse(document.getElementById('target-chart-data').textContent);
  var points = data.filter(function(point) {
    return point.y > 0;
  });
  var total = data.reduce(function(sum, point) {
    return sum + point.y;
  }, 0);
  Highcharts.setOptions({
    lang: {
      decimalPoint: ',',
      thousandsSep: '.'
    }
  });
  Highcharts.chart('chart-targets', {
    chart: {
      type: 'pie',
      height: 360,
      style: {
        fontFamily: 'inherit'
      },
      events: {
        render: function() {
          var center = this.series[0].center;
          if (!this.centerLabel) {
            this.centerLabel = this.renderer.text(String(total), 0, 0)
              .css({
                fontSize: '1.5rem',
                fontWeight: '800',
                pointerEvents: 'none'
              })
              .attr({
                fill: 'var(--ink)',
                zIndex: 5
              })
              .add();
          }
          var bounds = this.centerLabel.element.getBBox();
          this.centerLabel.attr({
            translateX: this.plotLeft + center[0] - bounds.x - bounds.width / 2,
            translateY: this.plotTop + center[1] - bounds.y - bounds.height / 2
          });
        }
      }
    },
    title: {
      text: null
    },
    credits: {
      enabled: false
    },
    tooltip: {
      pointFormat: '<b>{point.y}</b> ({point.percentage:.0f}%)'
    },
    legend: {
      enabled: false
    },
    plotOptions: {
      pie: {
        innerSize: '62%',
        dataLabels: {
          enabled: false
        },
        borderWidth: 2,
        cursor: 'pointer',
        point: {
          events: {
            click: function() {
              if (this.options.url) window.location.href = this.options.url;
            }
          }
        }
      }
    },
    series: [{
      name: 'Total',
      data: points
    }]
  });
}());
